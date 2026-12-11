# How the client and the game talk

The Skylanders Giants Client (`client.py`) connects to the Archipelago server. GiantsRecomp has no
network code for it: the two share plain text files in `Documents\Skylanders\Giants\Archipelago`.
Every field is separated by a tab; every line ends with `\n`. The client writes each of its files
whole to a `.tmp` file and renames it over the old one, so the game never reads half a file.

| File | Written by | Lines |
|---|---|---|
| `session.txt` | client | `key<TAB>value`: `connected` (1/0), `game`, `seed`, `slot`, `player`, `folder`, and every slot_data entry as `slot_data.<key>` (lists joined with `;`, dicts as `key=value;...`) |
| `<folder>/checks.txt` | game | `location id<TAB>location name`, appended once per check |
| `<folder>/items.txt` | client | every item received: `index, item id, item name, sender, sender's location, flags` |
| `<folder>/scouts.txt` | client | each of this slot's locations: `location id, item name, receiving player, flags` |
| `<folder>/messages.txt` | client | appended: `sent<TAB>item<TAB>player<TAB>flags` when one of this slot's checks sent an item to someone else |
| `game.txt` | game | `running` (1/0), `heartbeat` (Unix ms, written once a second while the game runs with Archipelago on), `folder`: the client says "Game connected" / "Game disconnected" from it (5 s without a heartbeat is disconnected) |
| `<folder>/shown.txt` | game | `items<TAB>n` and `messages<TAB>bytes`: how much was shown already, so a restart doesn't repeat pop-ups |

`<folder>` is `<seed>_<slot>`, given in `session.txt`. The game keeps using the last slot the client
connected, also while the client is closed. Items whose sender is `Archipelago` with no location
(the starting figures) don't pop up.

The client sends a location only if the server knows it for this slot, and sends the goal when
the last chapter's `Complete` location is checked (goal Kaos) or enough Legendary Treasure items
arrived (goal Legendary Treasures).

**Traced Hats** (option `traced_hats`): the game reports a chapter's first hats itself; for the rest,
the client reads GiantsRecomp's log (`*.log` in the folder set with `/logs`, with
`archipelago_script_trace = true`). A hat pickup is the trace line `value "collected" of "Save -
Collection Get/Set - Hat Collectable" = literal 1`. Its level comes from the last `use "..." in <level>`
line, and only lines after the game logged this slot's `slot folder` count. The k-th pickup in a chapter
is `<chapter>: Hat k`, and the client sends only the ones past the game's own. Pickups found are kept in
`<folder>/traced_hats.txt`, so a deleted log loses nothing.
