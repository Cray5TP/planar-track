"""Builds assets/before-after.png: a text pinned to the synthetic floor, static paste vs. planar_track homographies.
Run: python analysis/before_after.py"""
import pathlib, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from planar_track import corner_error, pin, render, text_overlay, track

def compose(before, after, cap_b, cap_a, out, W=1600, pad=30):
    """Two labelled panels (Before / After) with a wrapped caption under each, dark background."""
    pw = (W - 3 * pad) // 2
    f = lambda s: ImageFont.load_default(s)
    def wrap(t, font):
        lines, cur = [], ""
        for w in t.split():
            if font.getlength((cur + " " + w).strip()) > pw: lines.append(cur); cur = w
            else: cur = (cur + " " + w).strip()
        return "\n".join(lines + [cur])
    ims = []
    for im in (before, after):
        im = im.convert("RGB"); ims.append(im.resize((pw, round(im.height * pw / im.width)), Image.Resampling.LANCZOS))
    ph = max(i.height for i in ims)
    caps = [wrap(c, f(22)) for c in (cap_b, cap_a)]
    ch = max(c.count("\n") + 1 for c in caps) * 30
    can = Image.new("RGB", (W, pad + 56 + ph + 18 + ch + pad), (28, 30, 34)); d = ImageDraw.Draw(can)
    for i, (im, label, cap) in enumerate(zip(ims, ("Before", "After"), caps)):
        x = pad + i * (pw + pad)
        d.text((x, pad), label, font=f(34), fill=(240, 240, 240))
        can.paste(im, (x, pad + 56))
        d.multiline_text((x, pad + 56 + ph + 18), cap, font=f(22), fill=(175, 180, 190), spacing=6)
    can.save(out)


W, H, N = 960, 540, 400
frames, truth, info = render(N, (W, H), 0, color=True)
Hs, _ = track([cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in frames])
err = corner_error(Hs, truth, info["corners"])
rect = np.float32([[[.3 * W, .55 * H], [.7 * W, .55 * H], [.7 * W, .75 * H], [.3 * W, .75 * H]]])
ov = text_overlay("PLANAR TRACK", 120, (255, 255, 255))
# frame where the camera has moved the most, outside the occlusion window
oa, ob = info["occlusion"]
ts = [t for t in range(N) if not oa <= t <= ob]
t = max(ts, key=lambda t: np.abs(cv2.perspectiveTransform(rect, truth[t]) - rect).max())
before = pin(frames[t], ov, rect, np.eye(3))               # same text, pasted at its frame-0 spot
after = pin(frames[t], ov, rect, Hs[t])
for im in (before, after):                                  # ground-truth rectangle, thin green
    cv2.polylines(im, [cv2.perspectiveTransform(rect, truth[t]).astype(np.int32)], True, (90, 255, 90), 1, cv2.LINE_AA)
compose(Image.fromarray(cv2.cvtColor(before, cv2.COLOR_BGR2RGB)), Image.fromarray(cv2.cvtColor(after, cv2.COLOR_BGR2RGB)),
        f"Synthetic floor, frame {t}: the text pasted once at its frame-0 position slides off the plane. Green = where the plane really is.",
        f"Same frame, text warped by the homography planar_track estimated: corner error {err[t]:.2f} px against the green rectangle.",
        ROOT / "assets" / "before-after.png")
print(t, err[t])
