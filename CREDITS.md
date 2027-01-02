# Proof of Life

The [remix and instrumental session](demos/proof-of-life/README.md) have separate credits and are excluded from the general CC0 dedication. The remix samples Kanye West’s *Facts (OG)* and contains explicit language.

# The files in the example "Momo's show"

All of them may be used, changed and passed on for anything, also commercially (CC0 1.0). Nobody has to be named; thank you to those who made them.

| File | What | Made by | Changed here |
|---|---|---|---|
| `momo.vrm` | Momo, the singer | made for hemo by `tools/blender/momo.py` in hemo | |
| `booth.glb`, `ball.glb` | DJ booth, mirror ball | made for hemo by `tools/blender/party.py` in hemo | |
| `robot.glb` | Robot Expressive | [Tomás Laulhé (Quaternius)](https://quaternius.com), faces by [Don McCurdy](https://github.com/mrdoob/three.js/tree/dev/examples/models/gltf/RobotExpressive) | |
| `mage.glb`, `barbarian.glb` | [KayKit Adventurers](https://github.com/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0) | [Kay Lousberg](https://www.kaylousberg.com) | weapons and most animations taken out |
| `skeleton.glb` | [KayKit Skeletons](https://github.com/KayKit-Game-Assets/KayKit-Character-Pack-Skeletons-1.0) | [Kay Lousberg](https://www.kaylousberg.com) | most animations taken out |
| `pug.fbx`, `llama.fbx`, `sheep.fbx` | [Farm animals](https://opengameart.org/content/lowpoly-animated-farm-animal-pack) | [Quaternius](https://quaternius.com) | |
| `stage.fbx`, `truss.fbx`, `speaker.fbx`, `light.fbx` | [Lowpoly concert props](https://opengameart.org/content/lowpoly-concert-props) | [iPoly3D](https://www.patreon.com/ipoly3d/) | colored in the example, not in the file |

# The files in `ground/v1/`, for lands that look detailed

These may be used the same way (CC0 1.0). Each kind has a picture of its colors and one of its form: slope to the right and down, roughness and height, a quarter each. `source/tools/world/ground.py` makes them, repainted from the scans in colors of our own.

| File | Made from | By |
|---|---|---|
| `ground/v1/cobbles*.webp` | [Grey Stone Path](https://polyhaven.com/a/grey_stone_path) | [Poly Haven](https://polyhaven.com) |
| `ground/v1/rock*.webp` | [Marble Cliff 06](https://polyhaven.com/a/marble_cliff_06) | Poly Haven |
| `ground/v1/path*.webp` | [Dirt Aerial 03](https://polyhaven.com/a/dirt_aerial_03), [Rocky Trail](https://polyhaven.com/a/rocky_trail) | Poly Haven |
| `v1/city/pave/asphalt*.webp`, `slabs*`, `setts*`, `concrete*`, `blocks*` | [Asphalt Pit Lane](https://polyhaven.com/a/asphalt_pit_lane), [Pavement 04](https://polyhaven.com/a/pavement_04), [Patterned Cobblestone](https://polyhaven.com/a/patterned_cobblestone), [Dirty Concrete](https://polyhaven.com/a/dirty_concrete), [Stone Block Wall](https://polyhaven.com/a/stone_block_wall) | Poly Haven |
| `ground/v1/sand*.webp` | [Dense Sand](https://polyhaven.com/a/dense_sand), Dirt Aerial 03 | Poly Haven |
| `ground/v1/grass*.webp` | drawn blade by blade | made for hemo |

city/streets/*.glb: lamp posts, wall lamp, traffic light, bollard, bin, lantern: made for this project by source/tools/world/furniture.py, nothing of others in them. CC0.
## People (people/)

The crowd (part "Crowd") is made by the scripts in tools/people of hemo from these, all of them CC0 1.0:

- **MakeHuman data**: base mesh, shapes, skeleton weights, skins, eyes, brows, hair and basic clothes. MakeHuman Community, https://static.makehumancommunity.org/ (data of MPFB 2, LICENSE.ASSETS.md, and the "system assets" pack).
- **MakeHuman asset packs** suits 01, shirts 01, pants 01, shoes 01, hair 01: clothes by toigo, hair by rehmanpolanski and others, https://static.makehumancommunity.org/assets/assetpacks.html (only packs marked CC0).
- **Universal Animation Library 1 and 2**, standard edition. Quaternius, https://quaternius.itch.io/universal-animation-library

Changed: bodies of our own proportions set on two shared skeletons; clothes fitted, laid over each other, cut down in triangles, made neutral grey so that every person can wear another colour; all pictures laid out anew on two shared sheets, with slopes worked out from them; clips carried over to our skeletons, arms and hands posed anew for phones, umbrellas, bags and pockets, steps evened out so that feet stand still. No program code of MakeHuman or MPFB is in here.

## The city (city/)

Houses, signs and wares are made for hemo by source/tools/world/town.py, city.py, pieces.py, signs.mjs and rooms.py. From others, all CC0 1.0, by [Poly Haven](https://polyhaven.com):

- **Surfaces** (city/paint, by source/tools/world/skins.py, repainted and laid out anew): [box profile metal sheet](https://polyhaven.com/a/box_profile_metal_sheet), [concrete layers 02](https://polyhaven.com/a/concrete_layers_02), [concrete wall 003](https://polyhaven.com/a/concrete_wall_003), [concrete wall 007](https://polyhaven.com/a/concrete_wall_007), [corrugated iron](https://polyhaven.com/a/corrugated_iron), [granite tile](https://polyhaven.com/a/granite_tile), [green metal rust](https://polyhaven.com/a/green_metal_rust), [long white tiles](https://polyhaven.com/a/long_white_tiles), [painted metal shutter](https://polyhaven.com/a/painted_metal_shutter), [peeling painted wall](https://polyhaven.com/a/peeling_painted_wall), [rectangular facade tiles 02](https://polyhaven.com/a/rectangular_facade_tiles_02), [red brick 03](https://polyhaven.com/a/red_brick_03), [rusty metal 02](https://polyhaven.com/a/rusty_metal_02), [square tiled wall](https://polyhaven.com/a/square_tiled_wall), [wood shutter](https://polyhaven.com/a/wood_shutter).
- **Pieces** (by source/tools/world/scans.py, thinned to a few hundred triangles and one small picture each): [CashRegister 01](https://polyhaven.com/a/CashRegister_01), [Television 01](https://polyhaven.com/a/Television_01), [WetFloorSign 01](https://polyhaven.com/a/WetFloorSign_01), [caged hanging light](https://polyhaven.com/a/caged_hanging_light), [cardboard box 01](https://polyhaven.com/a/cardboard_box_01), [compost bags](https://polyhaven.com/a/compost_bags), [concrete road barrier](https://polyhaven.com/a/concrete_road_barrier), [exterior aircon unit](https://polyhaven.com/a/exterior_aircon_unit), [fire hydrant](https://polyhaven.com/a/fire_hydrant), [hand truck](https://polyhaven.com/a/hand_truck), [hanging industrial lamp](https://polyhaven.com/a/hanging_industrial_lamp), [industrial pastic container](https://polyhaven.com/a/industrial_pastic_container), [industrial pipe lamp](https://polyhaven.com/a/industrial_pipe_lamp), [industrial wall lamp](https://polyhaven.com/a/industrial_wall_lamp), [korean fire extinguisher 01](https://polyhaven.com/a/korean_fire_extinguisher_01), [korean public payphone 01](https://polyhaven.com/a/korean_public_payphone_01), [ladder sectioned 01](https://polyhaven.com/a/ladder_sectioned_01), [metal stool 01](https://polyhaven.com/a/metal_stool_01), [metal stool 02](https://polyhaven.com/a/metal_stool_02), [metal trash can](https://polyhaven.com/a/metal_trash_can), [modular airduct rectangular 01](https://polyhaven.com/a/modular_airduct_rectangular_01), [mounted fluorescent lights](https://polyhaven.com/a/mounted_fluorescent_lights), [old tyre](https://polyhaven.com/a/old_tyre), [outdoor table chair set 01](https://polyhaven.com/a/outdoor_table_chair_set_01), [planter box 01](https://polyhaven.com/a/planter_box_01), [planter box 02](https://polyhaven.com/a/planter_box_02), [planter box 03](https://polyhaven.com/a/planter_box_03), [plastic container](https://polyhaven.com/a/plastic_container), [plastic crate 01](https://polyhaven.com/a/plastic_crate_01), [plastic crate 03](https://polyhaven.com/a/plastic_crate_03), [plastic monobloc chair 01](https://polyhaven.com/a/plastic_monobloc_chair_01), [potted plant 04](https://polyhaven.com/a/potted_plant_04), [power box 01](https://polyhaven.com/a/power_box_01), [propane tank](https://polyhaven.com/a/propane_tank), [rollershutter door](https://polyhaven.com/a/rollershutter_door), [security camera 01](https://polyhaven.com/a/security_camera_01), [security camera 02](https://polyhaven.com/a/security_camera_02), [security light](https://polyhaven.com/a/security_light), [small lpg tank](https://polyhaven.com/a/small_lpg_tank), [small wooden table 01](https://polyhaven.com/a/small_wooden_table_01), [standing chalkboard 01](https://polyhaven.com/a/standing_chalkboard_01), [steel frame shelves 01](https://polyhaven.com/a/steel_frame_shelves_01), [street lamp 01](https://polyhaven.com/a/street_lamp_01), [trashbag](https://polyhaven.com/a/trashbag), [utility box 01](https://polyhaven.com/a/utility_box_01), [utility box 02](https://polyhaven.com/a/utility_box_02), [wicker basket 01](https://polyhaven.com/a/wicker_basket_01), [wooden crate 02](https://polyhaven.com/a/wooden_crate_02), [wooden stool 01](https://polyhaven.com/a/wooden_stool_01).

The letters on the signs are drawn with fonts under the SIL Open Font License 1.1, which are not shipped: Noto Sans TC, Noto Serif TC, LXGW WenKai, Reggae One, Mochiy Pop, Potta One, Yuji, Black Han Sans, Kanit, Chonburi, Lalezar, Baloo, Pacifico, Lobster, Bebas Neue, Righteous, Shrikhand, Oswald. The shops are invented.

## Vehicles (city/cars)

Made for hemo by source/tools/world/cars.py and cars-paint.mjs, of our own design. CC0.

## Pictures on the boards of the open city (city/sketch)

Our own: pictures of hemo taken while the city was built, and maps drawn from its plan. CC0 like the rest. What is seen in them is credited above.

## The anime duel "Mirror tide" (anime/)

All CC0 1.0.

- `hero.vrm`, `villain.vrm`: two of the [VRoid Studio CC0 models](https://opengameart.org/content/vroid-studio-cc0-models) by VRoidプロジェクト. Changed: the directions their cloth and hair face were smoothed, for clean cel shading (source/tools/anime/normals.py).
- Pillars, gate, fallen pillar and rubble: made for hemo by source/tools/anime/ruins.py.

## The statue and the candles of "Veil" (demos/veil/)

All CC0 1.0, by [Poly Haven](https://polyhaven.com):

- `statue.glb`: [gothic statue](https://polyhaven.com/a/gothic_statue). Changed: subdivided to 443,824 triangles, colour made neutral, its shading put into the colour picture.
- `candles.glb`: [brass candleholders](https://polyhaven.com/a/brass_candleholders). Changed: clean edges round the flames.
- `walls.glb`, `floor.glb`: a room made for hemo, with [grey plaster 02](https://polyhaven.com/a/grey_plaster_02) and [large floor tiles 02](https://polyhaven.com/a/large_floor_tiles_02). The shadow where the statue and the candles stand is painted into the floor.

## The projects, films and pictures of the examples (demos/)

Made in hemo, CC0 like the rest, except the two voices of North (demos/north), which are AI-generated speech, made for that film with OpenAI's Sound tool: see its README. What each example is made of is written in demos/KEY/README.md. Films and pictures show the models credited above. Letters in them are set in fonts under the SIL Open Font License 1.1.

## The project of Last ferry (demos/ferry/)

Made in hemo, CC0. It holds no files of others: see its [README](demos/ferry/README.md).

## The pictures on the cards (cards/)

Stills of the examples, 640 × 360, taken in hemo. What is seen in them is credited above, with the example.

| File | Shows |
|---|---|
| `cards/v1/anime.jpg`, `cards/v1/visit.jpg` | Mirror tide and A Small Visitor: the VRoid Studio CC0 models |
| `cards/v1/city.jpg` | the open city |
| `cards/v1/show.jpg` | Momo's show |
| `cards/v1/veil.jpg` | Veil: statue and candles by Poly Haven |
| `cards/v1/drawn.jpg`, `cards/v1/north.jpg`, `cards/v1/pencil.jpg`, `cards/v1/quiet.jpg`, `cards/v1/fair.jpg`, `cards/v1/ferry.jpg` | films made in hemo alone |
| `cards/v1/draw.jpg`, `cards/v1/launch.jpg`, `cards/v1/messages.jpg`, `cards/v1/orbit.jpg`, `cards/v1/record.jpg` | the small examples that come with hemo |
| `cards/v1/proof-of-life.jpg`, `cards/v1/new-players.jpg` | title cards with a chart of the notes. They belong to [Proof of Life](demos/proof-of-life/README.md), which is excluded from CC0 |

## Pictures of hemo (pictures/)

The editor with examples open, for the README and the docs of hemo: `pictures/v1/arrival-scene.png`, `pictures/v1/arrival-sketch.png`, `pictures/v1/draw-it-yourself.png`, `pictures/v1/last-ferry-reel.png`, `pictures/v1/last-ferry-scene.png`. Taken for hemo.

The same for the home page of hemo: `pictures/v1/home-sketch.webp` and `pictures/v1/home-scene.webp` show Arrival, `pictures/v1/home-modeling.webp` and `pictures/v1/home-reel.webp` show Last ferry, `pictures/v1/home-music.webp` shows the Melodic house start that comes with hemo. Taken for hemo.

The title picture of the README, `pictures/v1/hero.webp`, `pictures/v1/hero-moving.webp` and `pictures/v1/hero-narrow.png`, and the stills of the launch film, `pictures/v1/launch-film.jpg` and `pictures/v1/home-film.webp`: © dazacode, made for hemo. They show the hemo brand and are **excluded from the CC0 dedication**.

## What makes the examples (source/)

Code under the [GNU AGPL 3.0](source/LICENSE), not CC0. Code from others in it: [source/THIRD-PARTY-NOTICES.md](source/THIRD-PARTY-NOTICES.md).
