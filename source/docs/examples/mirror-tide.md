# Mirror tide

Ren holds out a fist. Yoru smiles and looks away. After forty seconds of fighting on the water, he tries the same gesture again.

[Watch the film](https://dazacode.github.io/hemo-packs/demos/anime/v1/Mirror-Tide.mp4) · [Open the editable project](https://dazacode.github.io/hemo-packs/demos/anime/v1/Mirror-Tide.hemo.json) · [Compare the movement](https://dazacode.github.io/hemo-packs/demos/anime/v1/Movement.mp4) · [Hear five isolated hits](https://dazacode.github.io/hemo-packs/demos/anime/v1/Impacts.wav)

**41.42 seconds · 24 fps · 994 pictures · 1920 × 1080 · stereo at 48 kHz**

Open **Home → Mirror tide** in [hemo](https://github.com/dazacode/hemo#getting-started). The first press downloads it with its models (46 MB). It uses [eight CC0 models](https://github.com/dazacode/hemo-packs/blob/main/CREDITS.md#the-anime-duel-mirror-tide-anime). The project stores references to the models, all 40 scenes, six boards, the 45-shot Reel and 81 sound cues. The MP4 plays on its own.

![Twelve frames covering the block, two misses, rib strike, fold, uppercut, fracture, beam, launch, final punch, blast and fist bump](https://dazacode.github.io/hemo-packs/demos/anime/v1/Beats.jpg)

## Follow the action

Start with [the silent comparison](https://dazacode.github.io/hemo-packs/demos/anime/v1/Movement.mp4). The left half hides the attack effects, limb smears, flashes and camera knocks. It keeps the sky, reflections, stone geometry and ink cuts. The right half shows the finished composite. Each side plays F226–365 followed by F613–807 at normal speed.

Film frames below count from **zero**. Scene rows count from **one**. Open **Sketch → 3 The storyboard** to compare the poses and camera angles with the Reel. Select a panel to see **Where to look** and **What changes**. Compare its **Match out** with **Match in** on the next panel. These drawings were made from the edited scenes. Three alternate scenes, 02b, 09b and 19, stay outside the cut.

| Film | Scene and row | Watch for |
| --- | --- | --- |
| F232–241 | 09 Guarded, row 14 | Yoru receives the punch on both forearms. Her elbows give and her knees sink before Ren takes his weight back. Two short sparks straddle the wrist. |
| F250–280 | 10 Change of level | Ren misses high, catches his balance, kicks over her head and tucks the leg back. The extra high punch is gone. Both misses carry air and cloth sounds. |
| F283–295 | 10, rows 40 and 48, then 10c | The jab goes below the raised guard. Yoru folds at F287. The other fist rises under her chin at F291 and stays there through two ink pictures. |
| F334–348 | 11, then 12 Through the stone, row 3 | Yoru retracts her kick. The first pillar parts at F346. Look for the broken crown above Ren, the moving reflection and the fragments behind his head. |
| F619–681 | 18 Clash, rows 7, 36, 46 and 63 | The centre presses toward Ren. His elbows close, the shoulder rises and the jaw tightens. The shoe slips and catches in 18b at F649–663. On returning to 18, follow the push back along his arms. |
| F696–735 | 20a, then 20 | The bent elbow at F723 carries across the cut at F724. The fist extends once. Two black frames follow. |
| F738–753 | 22 It lands, rows 1–6 | Palm and head stay put through F743. The jaw leaves first at F744, then the shoulders, hips and coat. Ren's shoulder continues forward. |
| F757–807 | 22b, then 23 | Two pillars break at F757 and F765. Follow Yoru to the right of the blast as she drops to one knee. |
| F898–899 | 23d Answered, row 9 | The fist from 02 returns. Compare Yoru's answer with the memory at F438–455. |

![Panel 12 in Sketch with the rib hit, its viewing cue and the guard and chin continuity notes](https://dazacode.github.io/hemo-packs/demos/anime/v1/Sketch.png)

The [research notes](https://dazacode.github.io/hemo/research/animation-research.html#decisions-for-the-films) explain three choices to try here. Separate effects from acting, check the projected pose, and carry the action through each cut. Compare the **Elbow cocked** cue on panels 35 and 36 with the actual shoulder at F723 and F724.

## Inspect a contact

**One footwork warning remains visible on purpose.** Check reel points to F739 in the editor, F738 in this film’s zero-based notes. Both ankles travel with Yoru’s hips in **22 It lands**. The framing hides her feet. The six pictures of contact lead into airborne knockback. Her root moves from X 0.35 to 16.4 and Y −6.14 to −2.14 in the source keys. The following wide shot shows both feet clear of the ground. A foot plant here would change the action. The automatic test recognises co-motion and asks for a review. It cannot determine the intended support from the ankle path alone.

In a paused Scene, open **Shot → Sheet → Arc → Review contact**. The [saved readings](https://dazacode.github.io/hemo-packs/demos/anime/v1/contacts.txt) include the commands and points. A pause of five intervals is six stationary pictures. The tool measures [point motion](https://dazacode.github.io/hemo/guides/impact.html), so the distance between a palm and a head joint includes the offset to the knuckle and the surface of the face. Check the silhouette in the film.

In 18 each **Beam** follows its caster's `@palms` joint and aims at the moving **Charge**. The measured pivot and the midpoint between the hands coincide in all 64 tested source rows on each loaded rig. Look below the hands for the warm and violet light on the water. The stone breaks are [computed during scene construction](../../demos/fracture.blood) from joint sweeps against the shaft. After manually moving a pillar or changing a flight path, check the split, reflected copy, chips, sound and camera timing together.

![Yoru at F742 with the striking actor hidden, before and after local right-cheek compression](https://dazacode.github.io/hemo-packs/demos/anime/v1/Cheek.png)

The crop hides Ren to expose the change at F742. Left uses zero pressure. Right uses **Acting → Cheek press R / L** at −98%. The patch follows the posed head and uses the mapped eyes for scale. It releases with the jaw. The default value of zero leaves other actors unchanged.

## Listen to the contacts

Solo **Hands and feet**, **Stone and water** or **Fire and current** in Reel. Bring back **Breath, cloth and air**, then **Score**. The percussion dips around the attacks. The [short WAV](https://dazacode.github.io/hemo-packs/demos/anime/v1/Impacts.wav) plays the original cues from the editor with space between them, without the accompanying score or sustained beam.

| Listen at | Cue | Placement in the film |
| --- | --- | --- |
| 0.15 s | High snap with a short wrist flutter | F232 |
| 0.95 s | Low, muffled rib hit | F283 |
| 1.75 s | Click and rising rush under the jaw | F291 |
| 2.55 s | Stone crack with a falling trail of chips | F346, repeated at F757 and F765 |
| 4.00 s | Electrical break and descending ring | F619 |

At F254 the fist misses. In the first screening a drum made it sound as though it had landed. The revised mix ducks that beat at 10.60 s. Across F254–255 the decoded sound is 10.3 dB quieter in RMS level. The drawings and the timing of the real hits stay the same.

The final punch retains its attack at 30.723 s, about 27 ms before the first exposed contact picture. The [sync check](https://dazacode.github.io/hemo-packs/demos/anime/v1/sync.json) compares the decoded film with the editor's mix. All 13 windows align at zero samples, including F738. The AAC decoder emits 1,552 additional samples at the end. Neither decoded channel clips.

## Reproduce the review

Use Node 22 or newer, Chrome with WebCodecs and WebGL, FFmpeg with libx264, and ffprobe. Put the eight [pack files](https://github.com/dazacode/hemo-packs/blob/main/CREDITS.md#the-anime-duel-mirror-tide-anime) in `packs/anime/` locally. Run from the repository root.

```sh
blood run tools/build -- release
node tools/anime/review.mjs /tmp/tide --movie --dry --cheek --frames 232,250,270,283,287,291,346,648,664,681,723,724,742,744,765,783,899
node tools/anime/proof.mjs /tmp/tide
blood test demos/anime*.blood demos/exchange_tests.blood demos/fracture.blood visual/model/cheek.blood visual/toon/fury.blood visual/parts/models.blood
```

The [review](../../tools/anime/review.mjs) loads the rigs and textures, saves and reopens the project, compares its contents, samples the contacts and exports both cuts through the editor. The [proof script](../../tools/anime/proof.mjs) checks decoded frame counts, sound alignment and cheek movement, then makes the comparison and stills. The original full-resolution film comes straight from hemo.
