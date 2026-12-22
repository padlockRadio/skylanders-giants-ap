"""Starts and stops what a test cycle needs, all in its own folder (testrun/, not in git): a copy of the
Archipelago install, a copy of the game's program, its own saves, figures and slot folder.

Nothing of the player's is opened for writing: the disc files are read where they are, saves and figures
are copies. Every program started here is in one Windows job, so it ends with this one however that ends,
and nothing else is ever closed.
"""
from __future__ import annotations

import ctypes
import re
import shutil
import socket
import subprocess
import threading
import time
from ctypes import wintypes
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "testrun"
AP = RUN / "ap"
GAME = RUN / "game"
DATA = RUN / "data" / "Skylanders" / "Giants"
SLOT = "CycleTest"
RECOMP = ROOT.parent / "GiantsRecomp"
ROM = RECOMP / "rom"


class Job:
    """A Windows job object that ends every process in it when this program ends."""

    def __init__(self) -> None:
        class Basic(ctypes.Structure):
            _fields_ = [("a", ctypes.c_int64), ("b", ctypes.c_int64), ("LimitFlags", wintypes.DWORD),
                        ("c", ctypes.c_size_t), ("d", ctypes.c_size_t), ("e", wintypes.DWORD),
                        ("f", ctypes.c_size_t), ("g", wintypes.DWORD), ("h", wintypes.DWORD)]

        class Extended(ctypes.Structure):
            _fields_ = [("basic", Basic), ("io", ctypes.c_uint64 * 6), ("m", ctypes.c_size_t * 4)]

        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.kernel.CreateJobObjectW.restype = wintypes.HANDLE
        self.kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        self.kernel.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        self.handle = self.kernel.CreateJobObjectW(None, None)
        info = Extended()
        info.basic.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not self.kernel.SetInformationJobObject(self.handle, 9, ctypes.byref(info), ctypes.sizeof(info)):
            raise ctypes.WinError(ctypes.get_last_error())

    def add(self, process: subprocess.Popen) -> None:
        if not self.kernel.AssignProcessToJobObject(self.handle, int(process._handle)):
            raise ctypes.WinError(ctypes.get_last_error())


JOB: Job | None = None


class Program:
    """One started program: its output read line by line into `lines` and a file."""

    def __init__(self, name: str, command: list, cwd: Path, log: Path) -> None:
        global JOB
        JOB = JOB or Job()
        self.name, self.lines, self.log = name, [], log
        log.parent.mkdir(parents=True, exist_ok=True)
        self.process = subprocess.Popen([str(c) for c in command], cwd=cwd, stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                        creationflags=subprocess.CREATE_NO_WINDOW)
        JOB.add(self.process)
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self) -> None:
        with self.log.open("w", encoding="utf-8") as f:
            for raw in self.process.stdout:
                line = raw.decode("utf-8", "replace").rstrip()
                self.lines.append(line)
                f.write(line + "\n")
                f.flush()

    def write(self, line: str) -> None:
        self.process.stdin.write((line + "\n").encode())
        self.process.stdin.flush()

    def running(self) -> bool:
        return self.process.poll() is None

    def wait_line(self, pattern: str, seconds: float, start: int = 0) -> str:
        end = time.time() + seconds
        at = start
        while time.time() < end:
            while at < len(self.lines):
                if re.search(pattern, self.lines[at]):
                    return self.lines[at]
                at += 1
            if not self.running():
                raise RuntimeError(f"{self.name} ended early (code {self.process.returncode}); see {self.log}")
            time.sleep(0.1)
        raise TimeoutError(f"{self.name}: no line like {pattern!r} in {seconds:.0f} s; see {self.log}")

    def stop(self) -> None:
        if self.running():
            self.process.terminate()
            try:
                self.process.wait(10)
            except subprocess.TimeoutExpired:
                self.process.kill()


def fresh_data() -> None:
    """The test's own saves, figures and slot folder, new from the copies taken once (testrun/*-master)."""
    shutil.rmtree(DATA.parent, ignore_errors=True)
    shutil.copytree(RUN / "saves-master", DATA)
    shutil.copytree(RUN / "figures-master", DATA.parent / "Figures")
    (DATA / "Archipelago").mkdir()


def other_game_running() -> bool:
    """A Giants already open is the player's: no test is started beside it."""
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq giantsrecompiled.exe", "/NH"], capture_output=True,
                         text=True, creationflags=subprocess.CREATE_NO_WINDOW).stdout
    return "giantsrecompiled.exe" in out


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def generate(seed: int | None, out: Path) -> Path:
    """A fresh multiworld of one slot, from testrun/ap/Players; its .archipelago file."""
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    command = [AP / "ArchipelagoGenerate.exe", "--outputpath", out, "--player_files_path", AP / "Players"]
    if seed is not None:
        command += ["--seed", str(seed)]
    done = subprocess.run([str(c) for c in command], cwd=AP, stdin=subprocess.DEVNULL, capture_output=True,
                          timeout=120, creationflags=subprocess.CREATE_NO_WINDOW)
    (out / "generate.log").write_bytes(done.stdout + done.stderr)
    made = list(out.glob("AP_*.zip"))
    if done.returncode or not made:
        raise RuntimeError(f"generation failed; see {out / 'generate.log'}")
    return made[0]


def start_server(multidata: Path, port: int, logs: Path) -> Program:
    server = Program("server", [AP / "ArchipelagoServer.exe", "--host", "127.0.0.1", "--port", port, "--disable_save",
                                multidata], AP, logs / "server.log")
    server.wait_line(r"server listening on|Hosting game at", 60)
    return server


def start_client(port: int, logs: Path) -> Program:
    client = Program("client", [AP / "ArchipelagoLauncherDebug.exe", "Skylanders Giants Client", "--", "--nogui",
                                "--folder", DATA / "Archipelago", "--game", GAME, "--logs", GAME / "logs",
                                "--name", SLOT, "--connect", f"127.0.0.1:{port}"], AP, logs / "client.log")
    client.wait_line(r"Connected\. The game's files", 60)
    return client


class Game(Program):
    def __init__(self, script: str, logs: Path, *settings: str) -> None:
        self.script = RUN / "tmp" / "input.txt"
        self.script.parent.mkdir(parents=True, exist_ok=True)
        self.script.write_text(script, encoding="utf-8")
        self.live = Path(str(self.script) + ".live")
        self.live.write_text("", encoding="utf-8")
        self.game_log = logs / "game.log"
        super().__init__("game", [GAME / "giantsrecompiled.exe", f"--user_data_root={DATA}", f"--game_data_root={ROM}",
                                  f"--input_script={self.script}", f"--log_file={self.game_log}", "--log_flush_interval=1",
                                  "--portal_mode=software", "--audio_mute=true", "--fullscreen=false",
                                  "--discord_presence=false", "--portal_menu_auto_open=false", *settings], GAME, logs / "game-output.log")

    def do(self, *lines: str) -> None:
        """Input script lines for the running game, now (GiantsRecomp's dev/input_script.h)."""
        with self.live.open("a", encoding="utf-8", newline="\n") as f:
            f.write("".join(line + "\n" for line in lines))

    def log_text(self) -> str:
        try:
            return self.game_log.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""
