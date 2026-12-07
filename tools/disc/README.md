# Disc scan tools

Read-only helpers that count pickups from your own Skylanders Giants Xbox 360 image. No game data
is stored in this repository; the counts they print went into `skylanders_giants/data/levels.py`.

    python -I tools/disc/scan.py "<path to Giants .iso>" actors.json
    python -I tools/disc/count.py actors.json
    python -I tools/disc/strings.py "<path to Giants .iso>" "<archive regex>" "<string regex>"

`xiso.py` reads the disc (XDVDFS), `iga.py` the Alchemy IGA v8 archives (`.bld`/`.arc`), `igz.py` the
IGZ v6 scenes inside them. The formats follow skylanders-portal's readers (`src/alchemy`, MIT).
