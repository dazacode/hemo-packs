# North

[Watch the film](https://dazacode.github.io/hemo-packs/demos/north/v1/North.mp4) · [Open the editable project](https://dazacode.github.io/hemo-packs/demos/north/v1/North.hemo.json) · [Compare the pose study](https://dazacode.github.io/hemo-packs/demos/north/v1/North-poses.mp4) · [Play the rough cut](https://dazacode.github.io/hemo-packs/demos/north/v1/North-rough.mp4)

[![Ida and the brass compass at sunset](https://dazacode.github.io/hemo-packs/demos/north/v1/Still.jpg)](https://dazacode.github.io/hemo-packs/demos/north/v1/North.mp4)

“Does it still work?”  
“It got me home.”

Ida asks a lighthouse keeper about an old compass. Watch which person takes its weight and where she looks once she has it. The story lasts nine seconds, with four cuts at 24 fps and 1,078 editable drawings in the main take. A fifth scene adds 178 drawings for a different handoff. The voices are synthetic performances made for this film with Sound. The project loads [Ida](https://dazacode.github.io/hemo-packs/demos/north/v1/ida.wav) and [the keeper](https://dazacode.github.io/hemo-packs/demos/north/v1/keeper.wav) from its pack. Hemo synthesises the water and brass contact separately.

## Follow the cut

Open **Home → North**. In Sketch, select a picture to visit that drawing in Scene or edit the direction of the shot. In Reel switch between **North**, **Pose study** and **Rough timing**. The rough cut repeats the last 12 pictures of Ida’s question with the sound muted. It holds the action at three poses a second. The final edit cuts that half-second pause and plays the drawing exposures at their intended cadence. The timing comparison changes both spacing and duration.

All numbers here start at one. The Scene sheet restarts at each cut.

| Reel | Scene | What to inspect |
|---|---|---|
| F1–48 | 01 · Doubt | Ida looks from the dial to the right. Compare the narrow consonants with the rounded lips at F25–26 and the opening at F27–30. Her scarf trails the head. |
| F49–102 | 02 · The crossing | The reverse looks past the red scarf. His gaze travels down and left. The lips meet at F70–71 on “me” and close on “home” by F81. His moustache obscures some of the movement. The dial rises into view. |
| F103–158 | 03 · Transfer | The gold sleeve enters from the left. The blue one leaves to the right. Both thumbs cover the rim at F127. The weight sinks at F133. Keep watching the fingertips until F139. |
| F159–216 | 04 · A bearing | Return to a wider view of Ida, her thumb still on the same edge. A small highlight stays on the metal as she blinks at F171–172, looks up and smiles. Her eyes lift before her chin. |

The lighthouse, horizon and two coloured sleeves establish the line of action. The insert looks down at the water. This is a drawn layout. Its depth comes from overlap, scale and a change in angle. The cut enlarges the dial and shifts it across the frame. Track the gold ring and the red point through that change.

## A timing guide versus three poses

![Original moving timing sketch of the exchange](https://dazacode.github.io/hemo-packs/demos/north/v1/handoff.gif)

I drew this [timing sketch](https://github.com/dazacode/hemo/blob/main/tools/review/guide.mjs) from simple shapes on a blank 480 × 270 canvas. I measured the red bearing on each of its 28 decoded exposures at 12 fps and transferred the centres to [a chart in Blood](../../demos/north_hands.blood). The final handoff uses twos and opens up to ones at local F23–34. The palms, overlapping thumbs, case and needle are separate drawings. The GIF supplies positions only.

The alternate take eases between an offer, contact and final hold on twos. Both takes have 56 pictures, the same camera, the same actors and the same sound. The dial meets the hands at F25 at the same height. They differ in spacing, rotation, needle motion and how the wrists take the weight.

| Test on the drawn case | Poses | GIF guide | Desired movement |
|---|---:|---:|---|
| F13 offer | 365 | 303 | Lift above Y315 |
| F25 contact | 330 | 330 | Meet at Y330 |
| F31 load | 329 | 365 | Sink at least 22 below contact |
| F49 overshoot | 288 | 274 | Rise at least 5 past the final position |
| F55 rest | 282 | 282 | Settle at Y282 |

Rounded Y values use the 1280 × 720 layout, positive down. The [test](../../demos/north_tests.blood) reads the ninth contour on the actual exposed brass cels. It converts the centre from 1920 × 1080 paper to layout coordinates. For each failed beat it applies one eased vertical correction to copies of the six hand and compass layers, falling to zero at adjacent anchors. It verifies the corrected heights, contact and unchanged holds.

The pose take needed **three grouped height edits**. The guide needed **zero**. These are director-chosen requirements for this performance. The count excludes making the GIF, redrawing fingers and finishing the needle. It cannot establish a general production-time advantage. A blind reviewer slightly preferred the guided lift and settle.

## Edit it with a collaborator

The [motion checks](https://dazacode.github.io/hemo/guides/watch.html) test the dial, the centre pin and both active grips. At normal speed watch when the keeper’s thumb actually clears the rim. Position checks cannot tell whether the hand looks convincing.

The [shared-project exercise](https://github.com/dazacode/hemo/blob/main/bench/handoff.mjs) works in a disposable browser profile. A change in Sketch asks for a wake in the water. The exercise reads the brief, opens the linked cut, makes two keys and two breakdowns, cleans the rough to a new strip, paints one exposure and checks the composite. It tries an outdated drawing revision and verifies that the correction survives. It tests undo and redo, saves to browser storage, reopens the document in a fresh page, compares all 216 pictures in reverse order and exports an MP4 with sound. Only F103–114 should change. None of these test marks are in the distributed film.

From the repository root, with a recent Node, Chrome for Testing and FFmpeg installed, run

```sh
blood run tools/build -- release
blood test demos/north_tests.blood
node tools/review/guide.mjs /tmp/north/handoff.gif
node tools/review/north.mjs --out /tmp/north
node bench/handoff.mjs --out /tmp/north/Wake.mp4
```

The first script prints the measured positions. The second verifies the editable project survives reimport and exports all three takes. Add `--frames 49,103,127,133,159,188` to render selected pictures instead.
