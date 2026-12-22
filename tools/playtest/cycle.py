"""One automatic test cycle: builds the mod and the APWorld, makes a seed, hosts it on this computer,
connects the client, starts the test copy of the game, runs the tests and closes what it started.

    python tools/playtest/cycle.py                    everything, with a new build
    python tools/playtest/cycle.py --only padlocks    some tests (comma separated); --list names them
    python tools/playtest/cycle.py --apworld <file>   tests that file instead of building one

Prints one line per test. Everything else is in testrun/logs/<time>/: results.json, the logs of the game,
the server and the client, and a picture for each failure. See README.md beside this file.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import harness
from harness import AP, ROOT, RUN
from play import HUB, Play
from tests import TESTS

CMAKE = Path(r"C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft"
             r"\CMake\CMake\bin\cmake.exe")


def run(command: list, log: Path, seconds: int = 400) -> None:
    done = subprocess.run([str(c) for c in command], cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True,
                          timeout=seconds, creationflags=subprocess.CREATE_NO_WINDOW)
    with log.open("ab") as f:
        f.write(done.stdout + done.stderr)
    if done.returncode:
        raise RuntimeError(f"{Path(str(command[0])).name} failed; see {log}")


def build(test_build: bool, logs: Path) -> Path:
    """The mod's DLL and the APWorld around it. The normal build is the one a player gets."""
    folder = RUN / ("mod-build" if test_build else "mod-build-normal")
    log = logs / "build.log"
    run([CMAKE, "-S", ROOT / "mod", "-B", folder, f"-DARCHIPELAGO_DEVTEST={'ON' if test_build else 'OFF'}"], log)
    run([CMAKE, "--build", folder, "--config", "Release"], log)
    out = logs / "apworld"
    run([sys.executable, ROOT / "tools" / "build_apworld.py", folder / "Release" / "archipelago.dll", out], log)
    return next(out.glob("*.apworld"))


def show(r: dict) -> dict:
    """One result's line, as soon as it is known."""
    print(f"{r['result'].upper():8}{r['test']}: {r['note']}" + (f" ({r['seconds']} s)" if "seconds" in r else ""), flush=True)
    return r


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", default="")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--apworld", type=Path)
    parser.add_argument("--test-build", action="store_true", help="the mod with the test commands (ap_devtest.cpp)")
    parser.add_argument("--seed", type=int)
    parser.add_argument("--minutes", type=float, default=20, help="the most the whole cycle may take")
    options = parser.parse_args()
    if options.list:
        for t in TESTS:
            print(f"{t.__name__}{' (test build)' if t.needs_test_build else ''}: {t.__doc__.strip()}")
        return 0
    only = [name for name in options.only.split(",") if name]
    if unknown := set(only) - {t.__name__ for t in TESTS}:
        parser.error(f"no test called {', '.join(sorted(unknown))}")
    chosen = [t for t in TESTS if t.__name__ in only or not only]

    if harness.other_game_running():
        print("NOT RUN: a Giants is open on this computer; nothing was started")
        return 2
    logs = RUN / "logs" / time.strftime("%Y%m%d-%H%M%S")
    logs.mkdir(parents=True)

    def out_of_time() -> None:
        print(f"FAIL  the cycle took over {options.minutes:g} minutes and was ended; logs in {logs}", flush=True)
        os._exit(3)  # the job object takes the programs started here with it

    watchdog = threading.Timer(options.minutes * 60, out_of_time)
    watchdog.daemon = True
    watchdog.start()

    began, programs, results, step = time.time(), [], [], "build"
    try:
        apworld = options.apworld or build(options.test_build, logs)
        target = AP / "custom_worlds" / "skylanders_giants.apworld"
        shutil.copyfile(apworld, target)
        step = "seed"
        harness.fresh_data()
        seed = harness.generate(options.seed, logs / "seed")
        step = "server"
        port = harness.free_port()
        server = harness.start_server(seed, port, logs)
        programs.append(server)
        step = "client"
        programs.append(harness.start_client(port, logs))
        step = "game start"
        game = Play("wait 1\ntap up\n", logs)
        programs.append(game)
        game.load_save()
        ready = time.time() - began
        for number, t in enumerate(chosen):
            step = t.__name__
            if t.needs_test_build and not options.test_build:
                results.append(show({"test": t.__name__, "result": "skipped", "note": "needs --test-build"}))
                continue
            start = time.time()
            with ThreadPoolExecutor(1) as pool:
                try:
                    if number:
                        game.jump(HUB)
                    note = pool.submit(t, game, server).result(t.seconds)
                    result = "pass"
                except Exception as e:  # a failure is a result: the next test goes on
                    result, note = "fail", f"{type(e).__name__}: {e}" if str(e) else f"over {t.seconds} s"
                    (logs / f"{t.__name__}.txt").write_text(traceback.format_exc(), encoding="utf-8")
                    if game.running():
                        shutil.copyfile(game.shot("failure"), logs / f"{t.__name__}.png")
                results.append(show({"test": t.__name__, "result": result, "note": note,
                                     "seconds": round(time.time() - start)}))
            if not game.running():
                raise RuntimeError(f"the game ended by itself (code {game.process.returncode})")
    except Exception as e:
        (logs / "cycle.txt").write_text(traceback.format_exc(), encoding="utf-8")
        results.append(show({"test": step, "result": "fail", "note": f"{type(e).__name__}: {e}"}))
    finally:
        for program in reversed(programs):
            if isinstance(program, Play) and program.running():
                program.do("quit")
                try:
                    program.process.wait(8)
                except subprocess.TimeoutExpired:
                    pass
            program.stop()
        watchdog.cancel()
    (logs / "results.json").write_text(json.dumps({
        "apworld": apworld.name if "apworld" in dir() else None, "test_build": options.test_build,
        "seconds": round(time.time() - began), "results": results}, indent=1), encoding="utf-8")
    failed = sum(r["result"] == "fail" for r in results)
    print(f"{len(results) - failed} of {len(results)} without a failure in {time.time() - began:.0f} s; logs in {logs}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
