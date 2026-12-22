"""Shot list for the demo video: which recorded ticks each shot shows, how fast, and from where. Writes renders/shots/<name>.json."""
import json, sys
import numpy as np
from pathlib import Path
draft = "--draft" in sys.argv; d = Path("renders/shots"); d.mkdir(parents=True, exist_ok=True)
A, AL = [.80, -.17, .27], [.262, .125, .058]                        # main angle; the subject sits left of centre so code fits on the right
B, BL = [.68, -.03, .19], [.262, .150, .052]
S = {                                                                # name: (tick ranges [(from, to, output frames)], camera keys [u, loc, look, lens, f-stop])
    "s01_intro": ([(20, 85, 75)], [[0, [.98, -.36, .40], [.20, .06, .05], 38, 8], [1, [.88, -.24, .30], [.255, .105, .05], 48, 8]]),
    "s02_stack": ([(100, 520, 150)], [[0, A, AL, 38, 8], [1, B, BL, 38, 7]]),
    "s03_knock": ([(590, 760, 120)], [[0, A, AL, 38, 8], [1, [.74, -.12, .21], AL, 38, 7]]),
    "s04_wrong": ([(760, 912, 50), (912, 912, 30)], [[0, [.74, -.12, .21], AL, 38, 7], [1, [.72, -.10, .20], AL, 38, 7]]),
    "s05_rewind": ([(912, 560, 42)], [[0, [.72, -.10, .20], AL, 38, 7], [1, A, AL, 38, 8]]),
    "s06_again": ([(1400, 1700, 60)], [[0, A, AL, 38, 8], [1, [.76, -.14, .23], AL, 38, 8]]),
    "s07_topple": ([(1890, 1990, 45), (1990, 2060, 60), (2060, 2085, 25)], [[0, B, BL, 38, 7], [1, [.62, .0, .15], BL, 38, 7]]),
    "s08_rewind": ([(2085, 1660, 40)], [[0, [.62, .0, .15], BL, 38, 7], [1, B, BL, 38, 7]]),
    "s09_centre": ([(2340, 2580, 60)], [[0, A, AL, 38, 8], [1, B, BL, 38, 7]]),
    "s10_yellow": ([(2720, 2990, 120)], [[0, B, BL, 38, 7], [1, [.62, -.0, .18], [.268, .145, .064], 40, 6]]),
    "s11_final": ([(2990, 3170, 135)], [[0, [.62, .0, .18], [.268, .125, .055], 42, 6], [1, [.585, -.135, .115], [.300, .137, .052], 44, 5]]),
}
for n, (R, cam) in S.items():
    T = np.concatenate([np.linspace(a, b, k) if a != b else np.full(k, float(a)) for a, b, k in R]); T = np.round(T, 2)
    json.dump(dict(frames=T.tolist(), cam=cam, spp=16 if draft else 40, size=[960, 540] if draft else [1600, 900], **(dict(start=len(T) * 2 // 3, end=len(T) * 2 // 3) if draft else {})), open(d / f"{n}{'_draft' if draft else ''}.json", "w"))
print(sum(k for R, _ in S.values() for *_, k in R), "frames")
