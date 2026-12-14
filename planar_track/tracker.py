"""Floor-plane (planar) tracker: KLT points -> one homography per frame (reference frame -> frame t).

Three switches, each can be turned off to see what it buys you:
  subpix   : sub-pixel corner refinement of new points, and a tighter 0.7 px forward-backward check
  magsac   : cv2.USAC_MAGSAC instead of plain RANSAC for the homography fit
  redetect : re-seed fresh points every 10 frames (not only when the pool drops below 250)
When too few points survive (blur, occlusion) the last frame-to-frame motion is extrapolated.
"""
import cv2
import numpy as np


def _detect(gray, mask=None, n=800):
    return cv2.goodFeaturesToTrack(gray, n, 0.008, 10, mask=mask)


def _subpix(gray, p):
    if p is None or len(p) == 0:
        return p
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_COUNT, 30, 0.01)
    return cv2.cornerSubPix(gray, p.astype(np.float32), (5, 5), (-1, -1), crit)


def track(grays, subpix=True, magsac=True, redetect=True):
    """grays: list of uint8 gray frames. Returns (Hs, log).

    Hs[t] maps frame-0 coordinates to frame-t coordinates (Hs[0] = identity).
    log[t] has the number of tracked points, the inlier count and the mode ("klt" or "predict").
    """
    g0 = grays[0]
    p = _detect(g0)
    if p is None:
        raise ValueError("no trackable features in the first frame")
    if subpix:
        p = _subpix(g0, p)
    pref, pt = p.copy(), p.copy()          # pref: point in frame-0 coordinates, pt: same point now
    Hs, log = [np.eye(3)], [dict(n=len(p), inl=len(p), mode="ref")]
    vel = np.eye(3)                        # last frame-to-frame motion, used for extrapolation
    lost_run = 0
    for t in range(1, len(grays)):
        g, gp = grays[t], grays[t - 1]
        mode, Hm, ninl = "klt", None, 0
        if len(pt) >= 8:
            nxt, ok, _ = cv2.calcOpticalFlowPyrLK(gp, g, pt, None, winSize=(31, 31), maxLevel=5)
            back, ok2, _ = cv2.calcOpticalFlowPyrLK(g, gp, nxt, None, winSize=(31, 31), maxLevel=5)
            fb = np.linalg.norm((back - pt).reshape(-1, 2), axis=1)
            good = (ok.ravel() == 1) & (ok2.ravel() == 1) & (fb < (0.7 if subpix else 1.0))
            pref, pt = pref[good], nxt[good]
            if len(pt) >= 12:
                meth = cv2.USAC_MAGSAC if magsac else cv2.RANSAC
                Hm, inl = cv2.findHomography(pref, pt, meth, 1.5 if magsac else 2.0)
                ninl = int(inl.sum()) if inl is not None else 0
                if Hm is not None and ninl < 12:
                    Hm = None
        if Hm is None:
            Hm, mode = vel @ Hs[-1], "predict"
        lost_run = lost_run + 1 if mode == "predict" else 0
        if lost_run > 6:                   # stop extrapolating after a while, hold the last pose
            Hm = Hs[-1]
        vel = Hm @ np.linalg.inv(Hs[-1])
        Hs.append(Hm)
        log.append(dict(n=len(pt), inl=ninl, mode=mode))
        if len(pt) < 250 or (redetect and t % 10 == 0):    # top up the pool, pin new points to frame 0
            m = np.full(g.shape, 255, np.uint8)
            for x, y in pt.reshape(-1, 2):
                cv2.circle(m, (int(x), int(y)), 10, 0, -1)
            new = _detect(g, m, 600)
            if new is not None:
                if subpix:
                    new = _subpix(g, new)
                pref = np.vstack([pref, cv2.perspectiveTransform(new, np.linalg.inv(Hm))]).astype(np.float32)
                pt = np.vstack([pt, new]).astype(np.float32)
    return Hs, log


def corner_error(Hs, truth, corners):
    """Mean distance (px) between tracked and true positions of `corners` ((1,4,2) float32), per frame."""
    f = lambda H: cv2.perspectiveTransform(corners, H).reshape(-1, 2)
    return np.array([np.linalg.norm(f(a) - f(b), axis=1).mean() for a, b in zip(Hs, truth)])
