<p align="center"><img src="assets/hero.png" alt="Pin text to the floor. 0.74 px off, measured." width="100%"></p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-191919?style=flat-square" alt="MIT"></a>
  <img src="https://img.shields.io/badge/python-3.9%2B-338ced?style=flat-square" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/tests-10_passing-00a888?style=flat-square" alt="10 tests passing">
  <img src="https://img.shields.io/badge/measured-0.74_px_vs_1.75_px-e76624?style=flat-square" alt="measured 0.74 px vs 1.75 px">
</p>

<h1 align="center">📌 A floor tracker that stays 0.74 px off,<br>where plain KLT drifts to 1.75 px.</h1>

<h3 align="center">KLT points, sub-pixel refinement, MAGSAC homography and re-detection, each one a switch.<br>Measured against exact ground truth on 10 synthetic clips (noise, shake blur, an occluder, a light drop).</h3>

<br>

<table align="center"><tr>
<td align="center" width="33%"><h2>🎯 −58%</h2><b>mean corner error</b><br><sub>0.74 px vs 1.75 px for KLT alone, better on 9 of 10 clips</sub></td>
<td align="center" width="33%"><h2>🧊 0.01 px</h2><b>drift per 100 frames after the shake</b><br><sub>KLT alone creeps 0.40 px per 100 frames</sub></td>
<td align="center" width="33%"><h2>⚡ 39 fps</h2><b>at 1920x1080, CPU only</b><br><sub>55 fps with re-detection off</sub></td>
</tr></table>

<p align="center"><a href="#-install">🚀 Install</a> · <a href="#-results">📊 Results</a> · <a href="#%EF%B8%8F-how-it-works">⚙️ How it works</a> · <a href="#%EF%B8%8F-limits">⚠️ Limits</a> · <a href="README.ko.md">🇰🇷 한국어</a></p>

<p align="center"><img src="assets/ablation.png" alt="Switch ablation: error per frame and mean error for KLT only, plus subpixel, plus MAGSAC, plus redetect" width="100%"></p>

<p align="center"><img src="assets/demo.gif" alt="Text pinned on a synthetic floor while the camera shakes, an object occludes it and the light drops; the green outline is ground truth" width="60%"></p>

## 🙋 New here?

Say you want to stick a title or logo onto the floor in a video so that it looks painted there, even while the camera moves. For that, the computer must work out, in every frame, exactly where the floor has moved to. This is called planar tracking. `planar-track` does it with a short script, and a simple tracker usually fails when the camera shakes and the picture blurs. This one keeps up. It is for video editors, VFX hobbyists and students of computer vision. The headline "0.74 px off" means that the four corners of the pinned rectangle are, on average, less than one dot (pixel) away from where they truly should be. A plain tracker is 1.75 dots off. Lower is better, and below 1 px is hard to see by eye.

### 📖 Words used here

- **Planar tracking / pin**: following a flat surface (here a floor) through a video and attaching text or a picture to it so it moves along with the surface.
- **Homography**: a 3x3 grid of numbers that describes how a flat surface looks from the camera: its shift, turn, zoom and perspective. One homography per frame is all you need to pin something to a floor.
- **Pixel (px) / sub-pixel**: a pixel is one dot of the picture; sub-pixel means measuring in fractions of a dot.
- **Corner error**: how far the four corners of the pinned rectangle are from their true positions. It is the score used here.
- **KLT (Lucas-Kanade)**: a classic method that follows small bright or dark spots from one frame to the next.
- **Forward-backward check**: follow a point forward and then backward; if it does not return to where it started, it was tracked badly and is dropped.
- **RANSAC / MAGSAC / USAC**: methods that fit a model to many points while ignoring the wrong ones (outliers). MAGSAC is a newer, more careful version.
- **Inlier / outlier**: a point that agrees with the model, and a point that does not (for example one that slipped).
- **Re-detection / re-seed**: finding fresh points to follow regularly so the tracker does not run out of them.
- **Ablation / leave-one-out**: a test in which each switch is turned on or off to see what each one really contributes.
- **Drift**: a small error that grows slowly over time, like a clock that runs a bit fast.
- **Synthetic footage / ground truth**: video made by code with a camera path that is known exactly, so the right answer is known and the error can be measured.
- **Sensor noise / motion blur / occluder**: grain in the picture, smear from a moving camera, and an object that passes in front of the floor.
- **95th percentile / worst frame / standard deviation**: the error value that 95% of frames stay below; the single worst frame; how widely results spread between clips.
- **fps**: frames per second, the tracking speed.
- **BGRA / warpPerspective**: a picture format with transparency; the OpenCV function that bends the overlay to fit the floor.
- **OpenCV / NumPy / CPU**: free Python tools for pictures and numbers; the normal processor, no graphics card needed.
- **pip / pytest**: Python's installer and its automatic test runner.

## Before → After

<p align="center"><img src="assets/before-after.png" alt="Before and after" width="100%"></p>

Left: a text pasted once at its frame-0 position on the synthetic floor, frame 382. Right: the same frame with the text warped by the homography `planar_track` estimated (0.67 px corner error). Made with `python analysis/before_after.py`.

## 🤔 Why

To put a title, a logo or a CG object on a floor in a shot, you need one homography per frame. A plain KLT tracker works until the camera shakes and the frame blurs, then it slips and never comes back. This repo is a small tracker (about 80 lines) that survives that, and it comes with a synthetic benchmark so you can see what each stage buys you instead of trusting a README.

| Switch | What it does | Default |
|---|---|:-:|
| `subpix` | sub-pixel corner refinement of new points, and a tighter 0.7 px forward-backward check | on |
| `magsac` | `cv2.USAC_MAGSAC` instead of plain RANSAC for the homography fit | on |
| `redetect` | re-seed fresh points every 10 frames, pinned to frame 0 through the current homography | on |

## 🚀 Install

<p align="center"><img src="assets/terminal.gif" alt="python -c tracking a synthetic clip, pin_text.py writing a video, pytest passing" width="88%"></p>

```sh
git clone https://github.com/Cray5TP/planar-track
cd planar-track
pip install -r requirements.txt        # numpy + opencv-python
```

```python
import cv2
from planar_track import track, pin, text_overlay

grays = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in frames]     # your frames
Hs, log = track(grays)                       # Hs[t]: frame-0 coordinates -> frame t
# track(grays, subpix=False, magsac=False, redetect=False) is the plain KLT baseline

rect = np.float32([[[400, 500], [1000, 500], [1000, 700], [400, 700]]])   # where the text sits in frame 0
out = pin(frames[t], text_overlay("HELLO"), rect, Hs[t])
```

Or from the command line: `python examples/pin_text.py` (synthetic clip, draws the ground truth in green) and `python examples/pin_text.py --video in.mp4 --rect x0,y0,x1,y1 --text "HELLO"`.

## 📊 Results

All numbers come from `python analysis/run_ablation.py` (raw output: [analysis/results.json](analysis/results.json)). Footage is **synthetic**: a procedural floor texture under a known camera path (translation, rotation, zoom, perspective), so the true homography of every frame is exact. Each clip has 400 frames at 960x540, sensor noise (sigma 4), a 28-frame camera shake rendered with motion blur, a dark object crossing the floor for 60 frames, and a lighting drop. 10 clips, 10 different textures and camera paths. The error is the mean distance of four plane corners (a rectangle covering half the frame) between the tracked and the true position.

| Setup | Mean error (px) | 95th percentile (px) | Worst frame (px) | Better than KLT only |
|---|--:|--:|--:|--:|
| KLT only | 1.75 | 3.54 | 5.78 | n/a |
| + subpixel | 1.83 | 3.72 | 6.11 | 6 of 10 |
| + MAGSAC | 2.21 | 4.09 | 5.67 | 6 of 10 |
| **+ redetect (all on)** | **0.74** | **1.32** | **3.07** | **9 of 10** |
| all on, no subpixel | 0.65 | 1.14 | 3.03 | 10 of 10 |
| all on, no MAGSAC | 1.47 | 2.70 | 4.32 | 6 of 10 |
| all on, no redetect | 2.21 | 4.09 | 5.67 | 6 of 10 |

<table><tr>
<td width="50%"><img src="assets/leave-one-out.png" alt="Fig. 2 leave one switch out"><br><sub><b>Fig. 2</b> Leave one switch out of the full tracker. Removing MAGSAC or re-detection at least doubles the error.</sub></td>
<td width="50%"><img src="assets/drift.png" alt="Fig. 3 drift after the shake"><br><sub><b>Fig. 3</b> Drift after the shake (frames 170 to 399): +0.01 px per 100 frames with everything on, +0.40 with KLT alone.</sub></td>
</tr><tr>
<td><img src="assets/fps.png" alt="Fig. 4 speed at 1080p"><br><sub><b>Fig. 4</b> Tracking speed at 1920x1080 (120 frames, best of 3). Re-detection costs about 30 percent.</sub></td>
<td><img src="assets/ablation.png" alt="Fig. 1 headline"><br><sub><b>Fig. 1</b> The headline figure again: mean over 10 clips.</sub></td>
</tr></table>

What the numbers say, without spin:

- **Before the shake every setup is under 0.3 px.** The damage happens in the 28-frame shake: the error jumps and then stays at an offset. All-on settles at about 1.1 px, KLT only at 2 to 3 px and creeping up.
- **MAGSAC and re-detection only work together.** Added one at a time, MAGSAC made the mean worse (2.21 px, driven by one clip where it diverged to 11.9 px; the other nine average 1.14 px); with re-detection on top it is the best chain. Taking either out of the full tracker at least doubles the error.
- **Sub-pixel refinement did not help on this footage.** The full tracker without it is slightly better (0.65 vs 0.74 px, 10 of 10 clips better than KLT only). The switch also tightens the forward-backward check to 0.7 px, which throws away more points under noise sigma 4. It stays on by default only because it is cheap; try turning it off on your footage.
- **Spread is large.** The standard deviation across clips is 0.32 px for all-on and 0.89 px for KLT only, so a single clip can fool you. 10 clips is enough to rank the full tracker against KLT only, not to rank the middle steps.

**How to read the numbers.** Mean error in px: lower is better. Under 1 px means the pinned text looks glued to the floor; 2 px or more starts to look like it floats or slides. The 95th percentile and the worst frame show the bad moments rather than the average, so they matter if one bad second would ruin a shot. Drift per 100 frames: should be near 0 (0.01 px here); a positive value means the text slowly creeps away. "Better than KLT only: 9 of 10" means that in 9 of the 10 test clips the full tracker beat the plain one; 10 of 10 would be perfect. Speed: for real-time playback you need at least your video's frame rate (25 to 60 fps); 39 fps at Full HD is enough for most. The note that the table does not rank the middle rows reliably is important: only the first and last rows should be compared with confidence.

Measured on one PC: AMD Ryzen (Family 25 Model 97, 32 threads), Python 3.12.8, OpenCV 5.1.0, NumPy 2.4.6, Windows, 2026-12-14. Speed is tracking only (frames already in memory). OpenCV uses all threads, so a laptop will be slower.

## ⚙️ How it works

1. `cv2.goodFeaturesToTrack` picks up to 800 corners in frame 0; each remembers its frame-0 position.
2. Every frame, pyramidal Lucas-Kanade moves the points forward, then backward; points that do not return to within 1 px (0.7 px with `subpix`) are dropped.
3. `cv2.findHomography` fits frame-0 position to current position with RANSAC (2 px) or MAGSAC (1.5 px). That matrix is `Hs[t]`.
4. When the pool falls below 250 points, or every 10 frames with `redetect`, new corners are detected away from existing points and mapped back to frame 0 through the inverse of the current homography.
5. If fewer than 12 inliers remain (heavy blur or occlusion), the last frame-to-frame motion is extrapolated for up to 6 frames, then the pose is held.

`planar_track/synth.py` is the benchmark footage generator, and `planar_track/pin.py` composites a BGRA image or text onto the plane with `warpPerspective(overlay, H @ to_ref)`.

```sh
python -m pytest -q tests                   # 10 tests, offline, about 7 s
python analysis/run_ablation.py             # about 20 min on 10 clips; --seeds 2 --frames 200 for a quick look
python analysis/make_figures.py             # needs matplotlib
```

## ⚠️ Limits

- **Synthetic footage only.** The texture is procedural noise plus tiles and blobs. Real floors (glossy, repetitive, low texture) are harder, and I did not measure on real video. The `--video` option of the example works on your own clips, but there is no ground truth there.
- **One plane, one reference frame.** There is no loop closure and no re-localisation after a long loss: the error that builds up in a shake stays. A full tracker for hard shots needs more (feature re-matching, direct image alignment).
- **Re-detection pins new points through the current estimate**, so it adds points but cannot correct an offset that already exists. That is why the error plateaus at about 1.1 px after the shake instead of returning to 0.
- **Foreground objects are not masked.** The occluder here is survived by outlier rejection only.
- **The ablation order matters.** Steps in the middle of the chain are noisy (see the 2.21 px outlier). Read the leave-one-out column too.
- CPU only, one machine, speed depends on thread count.

## ⭐ If this helped

Star the repo, and open an issue with a clip where it slips.

## 📄 License

MIT. No third-party footage or images are bundled; see [CREDITS.md](CREDITS.md).
