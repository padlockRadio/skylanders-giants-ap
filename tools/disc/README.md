# Disc scan tools

Read-only helpers that count pickups from your own Skylanders Giants Xbox 360 image. No game data
is stored in this repository; the counts they print went into `skylanders_giants/data/levels.py`.

    python -I tools/disc/scan.py "<path to Giants .iso>" actors.json
    python -I tools/disc/count.py actors.json
    python -I tools/disc/strings.py "<path to Giants .iso>" "<archive regex>" "<string regex>"
    python -I tools/disc/leveldef.py "<path to Giants .iso, or the extracted disc folder>"

`leveldef.py` prints each level's hat boxes as the level's own "_Level Defintion" lists them (the hat
counts in `levels.py` come from it).

`xiso.py` reads the disc (XDVDFS), `iga.py` the Alchemy IGA v8 archives (`.bld`/`.arc`), `igz.py` the
IGZ v6 scenes inside them. The formats follow skylanders-portal's readers (`src/alchemy`, MIT).
