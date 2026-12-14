"""Pin a text onto the floor of a clip and write an mp4.

python examples/pin_text.py                       # synthetic clip, also draws the ground-truth rectangle
python examples/pin_text.py --video in.mp4 --rect 400,500,1000,800 --text "HELLO"
rect is x0,y0,x1,y1 in pixels of the FIRST frame: where the text should sit on the floor.
"""
import argparse, pathlib, sys

import cv2
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from planar_track import pin, render, text_overlay, track


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", help="input clip; default is a synthetic one")
    ap.add_argument("--rect", help="x0,y0,x1,y1 in first-frame pixels")
    ap.add_argument("--text", default="PLANAR TRACK")
    ap.add_argument("--out", default="pinned.mp4")
    ap.add_argument("--frames", type=int, default=400)
    a = ap.parse_args()

    truth = None
    if a.video:
        cap, frames = cv2.VideoCapture(a.video), []
        while len(frames) < a.frames:
            ok, f = cap.read()
            if not ok:
                break
            frames.append(f)
        if not a.rect:
            sys.exit("--rect is required with --video")
        x0, y0, x1, y1 = map(float, a.rect.split(","))
        rect = np.float32([[[x0, y0], [x1, y0], [x1, y1], [x0, y1]]])
    else:
        frames, truth, info = render(a.frames, (960, 540), 0, color=True)
        w, h = 960, 540
        rect = np.float32([[[.3 * w, .55 * h], [.7 * w, .55 * h], [.7 * w, .75 * h], [.3 * w, .75 * h]]])
    Hs, _ = track([cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in frames])

    ov = text_overlay(a.text, 120)
    vw = cv2.VideoWriter(a.out, cv2.VideoWriter_fourcc(*"mp4v"), 30, (frames[0].shape[1], frames[0].shape[0]))
    for t, f in enumerate(frames):
        out = pin(f, ov, rect, Hs[t])
        if truth is not None:      # green = where the text really belongs
            q = cv2.perspectiveTransform(rect, truth[t]).astype(np.int32)
            cv2.polylines(out, [q], True, (80, 255, 80), 1, cv2.LINE_AA)
        vw.write(out)
    vw.release()
    print("wrote", a.out)


if __name__ == "__main__":
    main()
