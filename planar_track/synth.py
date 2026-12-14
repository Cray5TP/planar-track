"""Synthetic floor footage with exact ground truth: a textured plane under a known moving camera.

Degradations (each can be switched off): sensor noise, motion blur during a shake, a dark
object that crosses the plane (partial occlusion), and a lighting change. The returned
homographies map frame-0 coordinates to frame-t coordinates, exactly what `track` estimates.
"""
import cv2
import numpy as np


def make_texture(w, h, rng):
    """Colored 'floor': multi-scale noise, a warped tile grid and some stains. Float32 HxWx3 in 0..255."""
    n = np.zeros((h, w), np.float32)
    for s, a in ((3, 1.0), (8, .8), (20, .6), (60, .5)):
        n += a * cv2.GaussianBlur(rng.standard_normal((h, w)).astype(np.float32), (0, 0), s) * s ** .5
    n = (n - n.mean()) / n.std()
    img = np.repeat((128 + 38 * n)[..., None], 3, 2) * np.array([.92, 1.0, 1.08], np.float32)
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    wx, wy = xs + 6 * np.sin(ys / 47), ys + 6 * np.sin(xs / 53)
    line = (np.abs((wx % 96) - 48) > 46) | (np.abs((wy % 96) - 48) > 46)
    img[line] *= .62
    for _ in range(max(30, w * h // 30000)):   # stains and chips: hard corners to lock onto
        c = (int(rng.integers(0, w)), int(rng.integers(0, h)))
        col = [float(v) for v in rng.integers(40, 230, 3)]
        if rng.random() < .5:
            cv2.circle(img, c, int(rng.integers(4, 22)), col, -1)
        else:
            cv2.rectangle(img, c, (c[0] + int(rng.integers(6, 40)), c[1] + int(rng.integers(6, 40))), col, -1)
    return np.clip(img, 0, 255)


def camera(t, n, size, seed=0):
    """Known homography frame-0 -> frame-t at (float) frame t. Identity at t = 0."""
    w, h = size
    ph = np.random.default_rng(seed + 1000).uniform(0, 2 * np.pi, 5)
    u = lambda f, k: np.sin(2 * np.pi * f * t / n + ph[k]) - np.sin(ph[k])   # zero at t = 0
    a, b = .35 * n, .42 * n                                                   # shake window
    env = np.sin(np.pi * np.clip((t - a) / (b - a), 0, 1)) ** 2
    tx = .125 * w * u(1.3, 0) + env * .0104 * w * np.sin(2 * np.pi * .3 * t)
    ty = .15 * h * u(.9, 1) + env * .0185 * h * np.sin(2 * np.pi * .27 * t)
    th, s = .12 * u(.7, 2), 1 + .22 * u(.5, 3)
    p1, p2 = .18 / w * u(.6, 4), .18 / h * u(.8, 4)
    C = np.array([[1, 0, w / 2], [0, 1, h / 2], [0, 0, 1.]])
    M = np.array([[s * np.cos(th), -s * np.sin(th), 0], [s * np.sin(th), s * np.cos(th), 0], [p1, p2, 1.]])
    return np.array([[1, 0, tx], [0, 1, ty], [0, 0, 1.]]) @ C @ M @ np.linalg.inv(C)


def render(n=400, size=(960, 540), seed=0, noise=4.0, blur=True, occlusion=True, light=True, color=False):
    """Returns (frames, Hs_true, info). frames are gray uint8 unless color=True (BGR).

    info: dict with the four reference corners `corners` ((1,4,2) float32, in frame-0 coordinates)
    and the frame ranges of each degradation.
    """
    w, h = size
    rng = np.random.default_rng(seed)
    tex = make_texture(2 * w, 2 * h, rng)
    A = np.array([[1, 0, w / 2], [0, 1, h / 2], [0, 0, 1.]])                   # frame-0 coords -> texture coords
    xs = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    frames, Hs = [], []
    for t in range(n):
        Hs.append(camera(t, n, size, seed))
        k = 7 if (blur and .35 * n <= t <= .42 * n + 1) else 1                # sub-frames over a 1-frame shutter
        acc = np.zeros((h, w, 3), np.float32)
        for j in range(k):
            tt = t + (j / (k - 1) - .5 if k > 1 else 0)
            acc += cv2.warpPerspective(tex, A @ np.linalg.inv(camera(tt, n, size, seed)), size,
                                       flags=cv2.WARP_INVERSE_MAP | cv2.INTER_LINEAR)
        img = acc / k
        u = t / n
        if light:                                                              # dimming step + sweeping shade
            gain = 1 - .4 * np.clip((u - .6) / .05, 0, 1) + .12 * np.sin(2 * np.pi * 1.5 * u)
            img *= gain * (1 + .3 * np.tanh((xs - (.15 + .7 * u)) * 4))[..., None]
        if occlusion and .5 * n <= t < .65 * n:                                # dark object crosses the floor
            f = (t - .5 * n) / (.15 * n)
            m = np.zeros((h, w), np.float32)
            cv2.ellipse(m, (int(w * (-.1 + 1.2 * f)), int(h * .58)), (int(.12 * w), int(.25 * h)), 20, 0, 360, 1, -1)
            m = cv2.GaussianBlur(m, (0, 0), 2)[..., None]
            img = img * (1 - m) + np.array([40, 34, 30], np.float32) * m
        if noise:
            img += rng.normal(0, noise, img.shape).astype(np.float32)
        img = np.clip(img, 0, 255).astype(np.uint8)
        frames.append(img if color else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))
    corners = np.float32([[[.25 * w, .35 * h], [.75 * w, .35 * h], [.75 * w, .85 * h], [.25 * w, .85 * h]]])
    info = dict(corners=corners, shake=(int(.35 * n), int(.42 * n)), occlusion=(int(.5 * n), int(.65 * n)),
                light=(int(.6 * n), int(.65 * n)))
    return frames, Hs, info
