# Arrival

The last train has gone. Yoru is walking toward an empty bench when a firefly turns toward her. She draws back, then holds out her hand.

[Watch the film](https://dazacode.github.io/hemo-packs/demos/drawn/v1/Arrival.mp4) · [Get the editable project](https://dazacode.github.io/hemo-packs/demos/drawn/v1/Arrival.hemo.json) · [Build hemo](https://github.com/dazacode/hemo#run-it)

**9 seconds · 24 fps · 216 frames · 1920 × 1080 · silent**

Open **Home → Arrival** in hemo. The shot opens in Scene at frame 119, when the firefly lands. For the full film, switch to **Reel**, move the playhead to the start and press Play. For the making of the shot, switch to **Sketch**.

To open the saved version, download the raw `Arrival.hemo.json` file and choose **Home → Open a file**. The file includes the cels, camera, background, exposure sheet, Reel shot and nine boards. It needs no external assets. The MP4 is a separate viewing copy.

![The six beats of Arrival in Sketch, with links into Scene on the right](https://dazacode.github.io/hemo-packs/demos/drawn/v1/Sketch.png)

## Walk through the shot

Pick a board on the left. **Open in Scene** on the right takes you to the layer and frame in the film. **Sketch** takes you back. The illustrations are simplified copies of the finished poses. You can draw over them without changing the film.

| Board | What to try |
| --- | --- |
| 01 · The idea | Open the hand at F137. Watch her smile again at F205, after the light has left. Decide how long that second look needs. |
| 02 · Storyboard | Compare six poses inside one shot. Choose **Beside** or **Wipe** in Scene or Reel, then scrub. Watch how the space ahead of her becomes the space above her palm. |
| 03 · Layout and camera | Compare the platform tiles at F27 with the camera at F119. The background has depth. The character drawings sit on paper registered to the camera, with their own scale and position keys. |
| 04 · Walk and weight | Step from F3 through F37. Use a tile to check the planted foot. Watch the heel lift around the toe, then follow the shadow on S. The board centres the poses so you can compare the silhouettes. |
| 05 · Timing and smears | Open **F61 Smear** on B2. Step back to F60 and forward to F62. The fingers stretch for one frame. The next drawing holds for two frames, then the one at F64 holds for three. |
| 06 · Face and acting | Compare F119, F122 and F137. The eyes close before the smile. A1 carries the head, A2 the expression and A6 the loose hair and earring. |
| 07 · Cloth and shadow | Open **Cast shadow** at F119. Hide A7, then show it again. The sleeve reads in front of the chest because its shadow falls across the coat and stops at the cloth edge. |
| 08 · Paint and light | Follow C from approach through contact and release. If you move the light, check the warm colour on the fingers, cuff and chin as well. |
| 09 · Review and export | Run **Check cut** in Scene. Play the shot at speed in Reel. Use **Projects → Export** for a project file or **Reel → Export → MP4 → Full** for a movie. |

## Make a second take

Open a fresh example. On F61 choose **Draw** on B2 and adjust the trailing outline. Check F60, F61 and F62 together. Undo restores the previous shape. To add another drawing inside a hold, use **Sheet → Poses → Tween · In-betweens**. When fingers cross or the hand flips, draw a breakdown to establish the new silhouette. See [tweening](https://dazacode.github.io/hemo/guides/inbetween.html), [smears](https://dazacode.github.io/hemo/guides/smear.html) and [editing marks](https://dazacode.github.io/hemo/guides/ink.html).

The six storyboard panels already point into the finished Reel shot. **Make a rough reel** is for trying a separate animatic. The comparison overlay stays out of the film.

## How the Blood source makes the shot

- [Station blocking](../../demos/visit.blood) established the lens and body positions. The companion example **A Small Visitor** shows the 3D study and uses the [credited model pack](https://github.com/dazacode/hemo-packs/blob/main/CREDITS.md#the-anime-duel-mirror-tide-anime). Arrival ships its own [layout coordinates](../../demos/arrival/layout.blood) and [painted planes](../../demos/painted_station.blood).
- [Registration](../../demos/arrival/register.blood) and [walk timing](../../demos/arrival/walk.blood) keep the body and feet aligned as the camera moves. [Hand poses](../../demos/arrival/hand_keys.blood) and the [one-frame smear](../../demos/arrival/snap.blood) change the actual contours. The [exposure sheet](../../demos/arrival/levels.blood) gives different parts different holds.
- [Hair and earring motion](../../demos/arrival/overlap.blood) use damped springs. The [skirt](../../demos/arrival/hem.blood) responds to the knee. The [cast shadow](../../demos/arrival/depth.blood) follows the arm and clips to the coat. These passes are **baked into editable cels** when the starter is built. Moving a hand later requires reviewing its dependent drawings and shadows.
- The [board builder](../../demos/arrival_board.blood) and [process notes](../../demos/arrival_process.blood) use [flat colour studies](../../demos/arrival_studies.blood) made from the exposed drawings. No video model or flattened movie supplies the scene.

## Follow the same guide with an agent

With the [bridge](https://dazacode.github.io/hemo/reference/blender.html) connected, open Arrival and select **05 Timing and smears** in Sketch. Call `hemo_board` for the image, notes and links. Find the F61 picture named Smear. Send its `sk.scene|…` command with `hemo_send`, then send `sheet.read`. The reply should identify **B2 · Fingertips**, **F61** and **Smear**. Request `hemo_frame` at 2.5 seconds to inspect that drawing. Send `sketch|on` to return. [Message reference](https://dazacode.github.io/hemo/reference/protocol.html#boards).

## Further study

Follow the [scene workflow](https://www.youtube.com/watch?v=s1yY4Z27dHs), [exposure sheet](https://www.youtube.com/watch?v=t6zFMZL2y3M), [key drawings](https://www.youtube.com/watch?v=iOB7t6KtIFE), [perspective](https://www.youtube.com/watch?v=qzwdYEOEbAA), [camera moves](https://www.youtube.com/watch?v=AtJ38axsaTo) and [compositing](https://www.youtube.com/watch?v=MN518F3vOvE) lessons alongside the boards. For fabric, trace the tension outward from the shoulder in this [guide to folds](https://www.clipstudio.net/how-to-draw/archives/157926).

For a code comparison, look at the [robot film's beat list](https://github.com/ecooxai/fightingrobot-opus5-6/blob/main/src/beats.js) and the [Clay gait](https://github.com/andrewtdiz/anime-pilot/blob/mainline/models/gait.ts) and [spring](https://github.com/andrewtdiz/anime-pilot/blob/mainline/src/player/springs.ts) examples. Arrival implements its own timing and drawings in Blood.
