# The examples of hemo, and how to add one

The browser editor hemo comes with six offline examples. All others are downloads: a project file, with its models, pictures and sounds, that the app fetches when somebody presses the card on Home. They are kept in the public repository [hemo-packs](https://github.com/dazacode/hemo-packs) and served from https://dazacode.github.io/hemo-packs/. This page is also its README.

| Folder | What |
|---|---|
| [Proof of Life](demos/proof-of-life/README.md) | Music remix and separate instrumental session. Explicit audio. **Excluded from CC0.** |
| [`instruments/KEY/v1/`](instruments/README.md) | Optional recorded instruments. Each folder has its own license, credits and source list. |
| `v1/anime`, `v1/city`, `v1/show` | models and pictures of Mirror tide, Open city and Momo's show, from before each example had a folder |
| `demos/KEY/README.md` | what one example is, what it is made of and who may use it |
| `demos/KEY/v1/` | its files: the project (`.hemo.json`), what the project needs, and next to them films, pictures and measurements that the app does not fetch |

**Published files never change.** The app carries a SHA-256 of each file it fetches and refuses any other, and somebody may be using an older app. A new version lies beside the old one, in `v2/`.

**[Proof of Life](demos/proof-of-life/README.md) contains samples of Kanye West’s Facts (OG) and is excluded from the CC0 dedication.**

The [instrument packs](instruments/README.md) carry their own licenses, including the Artistic License 2.0 for the Javanese gamelan. Unless the README of an example says otherwise, all examples here are [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/): use it for anything. [Who made what](https://github.com/dazacode/hemo-packs/blob/main/CREDITS.md).

To open a project by hand, download its `.hemo.json` and choose **Open a file** on Home. Models and sounds that are files of their own only come with the card on Home.

## Add an example

No code. In a checkout of hemo:

1. **The files.** Export the project (**Projects → Export** in the sidebar) and put it in `packs/KEY/`, with any models, pictures and sounds it uses. `KEY` is short, in small letters, and stays for good. Git ignores `packs/`.
2. **The entry.** Write `site/demos/KEY/demo.json`, and put a still of 640 × 360 beside it as `card.jpg` (about 30 KB; both come with the app):

   ```json
   {
    "name": "Crossing",
    "group": "Drawn films",
    "order": 26,
    "blurb": "Hair, scarf and earring that swing after a drawn pose, 5 s",
    "project": "Crossing.hemo.json"
   }
   ```

3. **The list.** Run `python3 tools/packs.py`. It checks the entry, counts and hashes the files and writes `site/packs.json`, which is all the app reads.
4. **Try it before anybody can see it.** In two terminals:

   ```sh
   python3 tools/packs.py serve
   python3 tools/bridge.py
   ```

   Open http://localhost:8000/?packs=http://localhost:8126/ and use the card as a visitor would. Files not published yet come from `packs/`.
5. **Publish.** `python3 tools/packs.py copy ../hemo-packs` puts the new files where they belong in a checkout of hemo-packs. Add `demos/KEY/README.md` with what it is made of, look through everything for private things, commit and push. When the files are served, commit `site/demos/KEY` and `site/packs.json` in hemo and publish the app. In this order nobody meets a card whose files are missing.

### What an entry can say

| Field | |
|---|---|
| `name`, `blurb` | the card: a name, and one line that says what there is to see and how long it is |
| `group`, `order` | the heading it stands under, and a whole number that sorts all examples. A heading stands where its first example does |
| `project` | the project file in the pack. Without it the example is one of those built into the app |
| `assets` | models, pictures and sounds by the number they have in the project: `{"904001": "ida.wav"}`. A number belongs to one file for good, saved projects contain it. Take unused ones |
| `pack` | the folder in `packs/` when it is not the key: two examples that share models share a pack, and are downloaded and removed together |
| `version` | 2 or more when published files had to change: new and changed files go to `demos/KEY/v2/`, the others keep their address |
| `take_of` | the key of another example. This one gets no card, but the button **Second take** on that card |
| `listed` | `false` leaves it out of Home and the sidebar; tests and benchmarks can still open it |
| `open` | how it opens: `t` in seconds, `look: "camera"`, `scene: true` to stay in Scene when there is a reel, `draw` with the name of the layer to draw on |

### Change or remove one

- **Change files:** replace them in `packs/KEY/`, set `version` one higher if the old ones are published, and go on from step 3. Whoever has the example only fetches what changed.
- **Change the text or the still:** edit the folder in `site/demos/` and run `python3 tools/packs.py`. Nothing has to be published but the app.
- **Take one out:** delete its folder in `site/demos/` and run the command. The published files stay: older apps and links use them.

## In hemo itself

- `python3 tools/packs.py fetch` fills `packs/` from the published address. Benchmarks and some tools need it, the app does not.
- The projects of our own examples are made in code, in the package `demos/`, which is not part of the app: `blood run tools/dump -- north > packs/north/North.hemo.json`. `sh tools/dump/golden.sh` says whether any of them has changed.
- `?packs=ADDRESS` in the address of the app fetches from another copy of the published folders, and `?packs=direct` reads `packs/` without downloading.
