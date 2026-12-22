"""Object poses from one RGB-D image: colour masks, back-projection, rectangle fit. No simulator state is used."""
import cv2, numpy as np

HUE = dict(orange=(6, 18), yellow=(19, 34), green=(50, 85), blue=(100, 125))       # OpenCV hue, 0-179

def _points(mask, depth, cam):
    v, u = np.nonzero(mask); z = depth[v, u]; p = np.c_[(u - cam["cx"]) / cam["f"] * z, -(v - cam["cy"]) / cam["f"] * z, -z]
    return p @ cam["R"].T + cam["t"]

def _largest(mask, least=60):
    n, lab, st, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8)); k = 1 + int(np.argmax(st[1:, 4])) if n > 1 else 0
    return lab == k if k and st[k, 4] >= least else None

def detect(rgb, depth, cam, table_z, brick):
    """-> list of dicts: name, x, y, z (centre), yaw (deg, mod 90)."""
    h, s, v = cv2.split(cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)); out = []
    for name, (lo, hi) in HUE.items():
        m = _largest((h >= lo) & (h <= hi) & (s > 150) & (v > 45))
        if m is None: continue
        P = _points(m, depth, cam); top = np.percentile(P[:, 2], 85); T = P[np.abs(P[:, 2] - top) < .006]
        if len(T) < 40: continue
        (x, y), (a, b), ang = cv2.minAreaRect((T[:, :2] * 1000).astype(np.float32)); yaw = ang % 90; seen = min(a, b) / 1000 / brick
        out.append(dict(name=name, kind="brick", x=x / 1000, y=y / 1000, z=float(top - brick / 2), yaw=yaw - 90 if yaw > 45 else yaw, visible=round(float(min(seen, 1)), 2)))
    m = _largest(((h < 6) | (h > 172)) & (s > 150) & (v > 40), 400)
    if m is not None:
        P = _points(m, depth, cam); rim = P[P[:, 2] > np.percentile(P[:, 2], 98) - .008]; (x, y), r = cv2.minEnclosingCircle((rim[:, :2] * 1000).astype(np.float32))
        out.append(dict(name="bowl", kind="bowl", x=x / 1000, y=y / 1000, z=float(np.percentile(P[:, 2], 98)), yaw=0., visible=1.))
    m = _largest((s < 40) & (v > 190), 60)
    if m is not None:
        P = _points(m, depth, cam); P = P[np.abs(P[:, 2] - table_z) < .008]
        if len(P) > 60: (x, y), _, _ = cv2.minAreaRect((P[:, :2] * 1000).astype(np.float32)); out.append(dict(name="pad", kind="pad", x=x / 1000, y=y / 1000, z=table_z, yaw=0., visible=1.))
    return [{k: (round(float(x), 4) if isinstance(x, (float, np.floating)) else x) for k, x in o.items()} for o in out]
