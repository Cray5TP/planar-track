"""Pin a text or image onto the tracked plane using the per-frame homographies."""
import cv2
import numpy as np


def text_overlay(text, height=120, color=(255, 255, 255), pad=18):
    """BGRA image with `text` on a transparent background (OpenCV Hershey font, ASCII only)."""
    font, scale, thick = cv2.FONT_HERSHEY_DUPLEX, height / 40, max(2, height // 24)
    (tw, th), base = cv2.getTextSize(text, font, scale, thick)
    img = np.zeros((th + base + 2 * pad, tw + 2 * pad, 4), np.uint8)
    cv2.putText(img, text, (pad, pad + th), font, scale, (*color, 255), thick, cv2.LINE_AA)
    return img


def pin(frame, overlay, rect, H):
    """Composite a BGRA `overlay` onto `frame` (BGR) so it sits on the plane rectangle `rect`.

    rect: (1,4,2) corners in frame-0 coordinates (tl, tr, br, bl); H: frame-0 -> this frame.
    Returns a new frame.
    """
    h, w = overlay.shape[:2]
    to_ref = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), rect.reshape(4, 2))
    warped = cv2.warpPerspective(overlay, H @ to_ref, (frame.shape[1], frame.shape[0]), flags=cv2.INTER_LINEAR)
    a = warped[..., 3:4].astype(np.float32) / 255
    return (frame * (1 - a) + warped[..., :3] * a).astype(np.uint8)
