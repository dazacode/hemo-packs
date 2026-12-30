# What makes the examples

The code behind the examples and the models of [hemo](https://dazacode.github.io/hemo/), in the same folders it had there.

**This folder is not CC0.** It is under the [GNU AGPL 3.0](LICENSE), the licence of hemo. What it makes, the files in `demos/KEY/v1/`, `v1/`, `ground/`, `cards/` and `pictures/`, stays under the terms in [CREDITS.md](../CREDITS.md) and in the README of each example. Code from others: [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

| Folder | What |
|---|---|
| `demos/` | the projects of our own examples, in Blood. `demos/arrival` has the drawings of Arrival, `demos/desk` the pen that Arrival and North are drawn with |
| `visual/cast/ferry.blood`, `tools/cast/courier.json` | the shot list of Last ferry, and the same as a file to edit |
| `tools/dump` | writes the project file of an example, and compares all of them with their checksums |
| `tools/plan` | prints the plan of the city as JSON, which `tools/world/town.py` reads |
| `tools/arrival` | takes of Arrival II, and measurements of its hand and contacts |
| `tools/anime` | renders Mirror tide and checks its sound (`review.mjs`, `proof.mjs`), makes its stones (`ruins.py`), evens the shading of cloth and hair in a VRM (`normals.py`) |
| `tools/world` | houses, streets, vehicles and signs of the city, and the pictures of a detailed land (`ground.py`) |
| `docs/examples` | a walk-through of five films |

Momo, the props of Momo's show and the people of the city are made by `tools/blender` and `tools/people` in hemo.

## Build and test

It needs [Blood](https://github.com/anomalyco/blood) and a checkout of hemo beside this repository, in `../hemo`:

```sh
python3 source/run.py                      # does every example come out byte for byte as it was?
python3 source/run.py test                 # the tests of the examples
python3 source/run.py dump north > North.hemo.json
python3 source/run.py -- blood run tools/plan
python3 source/run.py --hemo PATH test     # with a checkout somewhere else
```

Blood takes packages only from real folders inside one checkout, not from beside it and not through a link. So `run.py` copies hemo and this folder together into `out/hemo-packs` of the hemo checkout, which git ignores there, and works in that copy. Commands in the walk-throughs, such as `blood test demos/north_tests.blood`, run there too: put `python3 source/run.py --` before them. Change files here, not in the copy.

`tools/dump/golden.sha256` has the checksum of each example as it was last published. An example that is meant to change is a new version: `python3 source/run.py write`, and its project file goes to `demos/KEY/v2/`. After a change of `ferry.blood`, `python3 source/run.py recipe` writes `courier.json` again.
