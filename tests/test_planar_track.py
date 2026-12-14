import pathlib, sys

import cv2
import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from planar_track import corner_error, pin, render, text_overlay, track

SMALL = dict(n=60, size=(480, 270))


def test_ground_truth_homographies():
    # no degradations: warping frame 0 by the true H must reproduce frame t
    fr, Hs, _ = render(**SMALL, seed=1, noise=0, blur=False, occlusion=False, light=False)
    assert np.allclose(Hs[0], np.eye(3))
    for t in (20, 59):
        w = cv2.warpPerspective(fr[0], Hs[t], (480, 270))
        core = (slice(80, 190), slice(140, 340))
        assert np.abs(w[core].astype(int) - fr[t][core]).mean() < 6


def test_render_is_deterministic_and_has_degradations():
    a, _, info = render(**SMALL, seed=2)
    b, _, _ = render(**SMALL, seed=2)
    assert all((x == y).all() for x, y in zip(a, b))
    clean, _, _ = render(**SMALL, seed=2, noise=0, occlusion=False, light=False, blur=False)
    t = int(.55 * SMALL["n"])                                   # inside the occlusion window
    assert np.abs(a[t].astype(int) - clean[t]).mean() > 3
    assert info["corners"].shape == (1, 4, 2)


def test_full_tracker_follows_plane():
    fr, Ht, info = render(n=100, size=(640, 360), seed=3)
    Hs, log = track(fr)
    e = corner_error(Hs, Ht, info["corners"])
    assert len(Hs) == 100 and np.allclose(Hs[0], np.eye(3))
    assert e.mean() < 2.0 and e.max() < 8.0


@pytest.mark.parametrize("sw", [dict(subpix=False, magsac=False, redetect=False), dict(redetect=False)])
def test_switches_run(sw):
    fr, Ht, info = render(n=40, size=(480, 270), seed=4, occlusion=False)
    Hs, _ = track(fr, **sw)
    assert corner_error(Hs, Ht, info["corners"]).mean() < 4.0


def test_static_video_gives_identity():
    g = render(n=1, size=(480, 270), seed=5)[0][0]
    Hs, _ = track([g] * 10)
    assert max(np.abs(H - np.eye(3)).max() for H in Hs) < 1e-2


def test_blank_video_raises():
    with pytest.raises(ValueError):
        track([np.zeros((100, 100), np.uint8)] * 3)


def test_corner_error_zero_and_shift():
    c = np.float32([[[0, 0], [10, 0], [10, 10], [0, 10]]])
    shift = np.array([[1, 0, 3], [0, 1, 4], [0, 0, 1.]])
    assert corner_error([np.eye(3)], [np.eye(3)], c)[0] == 0
    assert abs(corner_error([shift], [np.eye(3)], c)[0] - 5) < 1e-5


def test_pin_lands_on_mapped_rect():
    rect = np.float32([[[20, 20], [60, 20], [60, 40], [20, 40]]])
    H = np.array([[1, 0, 30], [0, 1, 10], [0, 0, 1.]])           # plane shifts by (30, 10)
    ov = np.full((20, 40, 4), 255, np.uint8)
    out = pin(np.zeros((100, 150, 3), np.uint8), ov, rect, H)
    assert out[30:48, 55:85].min() == 255                         # inside the shifted rect
    assert out[:5].max() == 0 and out[:, :30].max() == 0         # outside stays black


def test_text_overlay_has_alpha():
    ov = text_overlay("FLOOR")
    assert ov.shape[2] == 4 and ov[..., 3].max() == 255 and ov[0, 0, 3] == 0
