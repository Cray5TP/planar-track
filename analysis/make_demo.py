"""Renders assets/demo.gif: a text pinned on the synthetic floor, with the ground-truth rectangle in green.

Needs ffmpeg on PATH. Output size is small on purpose (README GIF).
"""
import pathlib, shutil, subprocess, sys, tempfile
import cv2, numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from planar_track import corner_error, pin, render, text_overlay, track

W, H, N, STEP = 960, 540, 400, 5
frames, truth, info = render(N, (W, H), 0, color=True)
Hs, _ = track([cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in frames])
err = corner_error(Hs, truth, info["corners"])
rect = np.float32([[[.3 * W, .55 * H], [.7 * W, .55 * H], [.7 * W, .75 * H], [.3 * W, .75 * H]]])
ov = text_overlay("PLANAR TRACK", 120, (255, 255, 255))
events = [(info["shake"], "camera shake + motion blur"), (info["occlusion"], "object occludes the floor"),
          (info["light"], "lighting drops")]
ffmpeg = shutil.which("ffmpeg")
with tempfile.TemporaryDirectory() as tmp:
    for i, t in enumerate(range(0, N, STEP)):
        out = pin(frames[t], ov, rect, Hs[t])
        cv2.polylines(out, [cv2.perspectiveTransform(rect, truth[t]).astype(np.int32)], True, (90, 255, 90), 1, cv2.LINE_AA)
        cv2.rectangle(out, (0, 0), (W, 34), (20, 20, 20), -1)
        label = next((s for (a, b), s in events if a <= t <= b), "")
        cv2.putText(out, f"frame {t:3d}   error {err[t]:.2f} px   green = ground truth", (10, 23), cv2.FONT_HERSHEY_SIMPLEX, .6, (230, 230, 230), 1, cv2.LINE_AA)
        if label:
            cv2.putText(out, label, (W - 20 - 9 * len(label), 23), cv2.FONT_HERSHEY_SIMPLEX, .6, (40, 150, 255), 1, cv2.LINE_AA)
        cv2.imwrite(f"{tmp}/f{i:04d}.png", cv2.resize(out, (480, 270), interpolation=cv2.INTER_AREA))
    out = ROOT / "assets" / "demo.gif"
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-framerate", "12", "-i", f"{tmp}/f%04d.png", "-vf",
                    "split[a][b];[a]palettegen=max_colors=64:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle",
                    "-loop", "0", str(out)], check=True)
    print("wrote", out, out.stat().st_size // 1024, "KB")
