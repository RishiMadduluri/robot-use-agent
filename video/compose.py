"""Composite the demo video from rendered shots, the recorded transcript and the results.  python video/compose.py [--out renders/demo.mp4]"""
import glob, json, subprocess, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
W, H, FPS = 1920, 1080, 30; INK, MUT, PAPER = (22, 24, 28), (108, 112, 120), (247, 246, 243); GOOD, BAD, HOT = (18, 128, 72), (196, 43, 36), (42, 96, 214)
def font(size, w=400, mono=False):
    f = ImageFont.truetype("/System/Library/Fonts/SFNSMono.ttf" if mono else "/System/Library/Fonts/SFNS.ttf", size)
    try: ax = f.get_variation_axes(); f.set_variation_by_axes([w if b"eight" in a["name"] else min(max(size, a["minimum"]), a["maximum"]) if b"ptical" in a["name"] else a["default"] for a in ax])
    except OSError: pass
    return f
F = {}
def T(d, xy, s, size, w=400, col=INK, mono=False, anchor="la"): k = (size, w, mono); F.setdefault(k, font(*k)); d.text(xy, s, font=F[k], fill=col, anchor=anchor)
def width(s, size, w=400, mono=False): k = (size, w, mono); F.setdefault(k, font(*k)); return F[k].getlength(s)
def ease(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def frames(shot): return sorted(glob.glob(f"renders/frames/{shot}/f_*.png"))

class Out:
    def __init__(self, path): self.p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", path], stdin=subprocess.PIPE); self.n = 0; self.last = None
    def put(self, im, fade=0):
        a = np.asarray(im.convert("RGB")); self.last = a; self.p.stdin.write(a.tobytes()); self.n += 1
    def close(self): self.p.stdin.close(); self.p.wait(); print(self.n / FPS, "s")

def panel(im, items, k, top=150):
    """Right column. items: (appear frame, kind, text...). Cards slide in and stay."""
    o = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(o); x, y, w = 1130, top, 700
    for t0, kind, *a in items:
        u = ease((k - t0) / 9)
        if u <= 0: continue
        dx = int(40 * (1 - u)); al = int(255 * u); c = lambda rgb: (*rgb, al)  # noqa: E731
        if kind == "say":
            L = a[0]; h = 44 * len(L) + 24; [T(d, (x + dx, y + 10 + 44 * i), s, 31, 500, c(INK)) for i, s in enumerate(L)]; y += h
        if kind == "code":
            L = a[0]; h = 38 * len(L) + 40; d.rounded_rectangle((x + dx, y, x + dx + w, y + h), 18, fill=(24, 26, 31, int(242 * u))); shown = int(max(0, k - t0 - 5) * 2.6)
            for i, s in enumerate(L):
                part = s[:max(0, shown)]; shown -= len(s); col = (140, 146, 158) if s.strip().startswith("#") else (232, 234, 238); T(d, (x + dx + 26, y + 20 + 38 * i), part, 25, 450, c(col), True)
            y += h + 18
        if kind == "check":
            ok, name, why = a; col = GOOD if ok else BAD; h = 92; d.rounded_rectangle((x + dx, y, x + dx + w, y + h), 18, fill=(255, 255, 255, int(236 * u))); cx, cy = x + dx + 46, y + 46; d.ellipse((cx - 20, cy - 20, cx + 20, cy + 20), fill=c(col))
            d.line([(cx - 9, cy + 1), (cx - 2, cy + 8), (cx + 10, cy - 7)] if ok else [(cx - 8, cy - 8), (cx + 8, cy + 8)], fill=(255, 255, 255, al), width=5)
            if not ok: d.line([(cx - 8, cy + 8), (cx + 8, cy - 8)], fill=(255, 255, 255, al), width=5)
            T(d, (x + dx + 86, y + 16), name, 27, 600, c(INK), True); T(d, (x + dx + 86, y + 52), why, 23, 450, c(MUT)); y += h + 14
    im.alpha_composite(o)
def tag(im, L, k, col=INK):
    """Headline above the panel, in the clear right-hand column. Returns where the panel starts."""
    o = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(o); u = ease(k / 10); [T(d, (1130, 96 + 66 * i), s, 56, 700, (*col, int(255 * u))) for i, s in enumerate(L)]; im.alpha_composite(o); return 96 + 66 * len(L) + 34
PLATE = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(PLATE).rounded_rectangle((1112, 988, 1830, 1064), 14, fill=(240, 239, 235, 200))
def base(path): return Image.fromarray(cv2.cvtColor(cv2.resize(cv2.imread(path), (W, H), interpolation=cv2.INTER_LANCZOS4), cv2.COLOR_BGR2RGB)).convert("RGBA")
def foot(im, s="SIMULATION, sped up. Code shortened from the recorded run. Checks and rollback read simulator state."): im.alpha_composite(PLATE); T(ImageDraw.Draw(im), (1130, 1000), "SIMULATION, sped up. Code shortened from the recorded run.", 22, 450, MUT); T(ImageDraw.Draw(im), (1130, 1030), "Checks and rollback read simulator state.", 22, 450, MUT)

HERO = np.load("blender/hero.npz"); ID = {str(n).split("|")[0]: i for i, n in enumerate(HERO["names"]) if str(n).split("|")[0] in ("green", "blue", "yellow")}; SIZE = .0317
def lens(name, k):
    """The render camera of frame k as a function from world points to pixels."""
    J = json.load(open(f"renders/shots/{name}.json")); K, n = J["cam"], max(len(J["frames"]) - 1, 1); w = ease(min(k, n) / n); a, b = K[0], K[-1]; L = lambda i: np.array(a[i], float) * (1 - w) + np.array(b[i], float) * w  # noqa: E731
    p, l = L(1), L(2); f = (l - p) / np.linalg.norm(l - p); x = np.cross(f, [0, 0, 1]); x /= np.linalg.norm(x); y = np.cross(x, f); g = W * float(L(3)) / 36; t = int(J["frames"][min(k, n)])
    return (lambda q: (W / 2 + g * ((q - p) @ x) / ((q - p) @ f), H / 2 - g * ((q - p) @ y) / ((q - p) @ f))), t
def ghost(im, name, k, label, u):
    """Outline where blue belongs on green, and the measured distance to where it is."""
    if u <= 0: return
    P, t = lens(name, k); g, b = (HERO["pos"][t, ID[c]].astype(float) for c in ("green", "blue")); q = HERO["quat"][t, ID["green"]]; c = g + [0, 0, SIZE]; yaw = 2 * np.arctan2(q[3], q[0]); h = SIZE / 2; ax, ay = np.array([np.cos(yaw), np.sin(yaw), 0]) * h, np.array([-np.sin(yaw), np.cos(yaw), 0]) * h; az = np.array([0, 0, h])
    o = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(o); al = int(255 * u); C = {(i, j, m): c + i * ax + j * ay + m * az for i in (-1, 1) for j in (-1, 1) for m in (-1, 1)}
    for a in C:
        for e in C:
            if a < e and sum(x != y for x, y in zip(a, e)) == 1:
                A, B = np.array(P(C[a])), np.array(P(C[e])); n = max(int(np.linalg.norm(B - A) / 9), 2); [d.line((*(A + (B - A) * i / n), *(A + (B - A) * (i + .6) / n)), fill=(*BAD, al), width=4) for i in range(n)]
    A, B = np.array(P(c)), np.array(P(b)); E = A + (B - A) * u; d.line((*A, *E), fill=(255, 255, 255, al), width=9); d.line((*A, *E), fill=(*BAD, al), width=5); [d.ellipse((z[0] - 9, z[1] - 9, z[0] + 9, z[1] + 9), fill=(*BAD, al), outline=(255, 255, 255, al), width=3) for z in (A, E)]
    top = min(P(v)[1] for v in C.values()); x = min(A[0] + 26, 1096 - width(label, 34, 700) - 36); d.rounded_rectangle((x, top - 74, x + width(label, 34, 700) + 36, top - 18), 14, fill=(*BAD, al)); T(d, (x + 18, top - 68), label, 34, 700, (255, 255, 255, al)); im.alpha_composite(o)

def shot(out, name, items=(), cap=None, hold=0, rewind=False, at=0, note=None):
    P = frames(name)
    for i in range(len(P) + hold):
        im = base(P[min(i, len(P) - 1)])
        if rewind:
            a = np.asarray(im.convert("RGB")).astype(np.int16); s = 10; a = np.dstack([np.roll(a[..., 0], s, 1), a[..., 1], np.roll(a[..., 2], -s, 1)]); a[:, :s] = a[:, s:s + 1]; a[:, -s:] = a[:, -s - 1:-s]; a[::4] = a[::4] * 9 // 10; im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA"); d = ImageDraw.Draw(im); [d.polygon([(1168 + 44 * j, 106), (1130 + 44 * j, 131), (1168 + 44 * j, 156)], fill=HOT) for j in (0, 1)]; T(d, (1232, 96), "Rewind.", 56, 700, HOT)
        if note: ghost(im, name, i, note[2], ease((i - note[0]) / 10) * ease((note[1] - i) / 6))
        panel(im, items, i + at, tag(im, cap, i + at) if cap else 196)
        foot(im); out.put(im)

def card(out, lines, n):
    for k in range(n):
        im = Image.new("RGBA", (W, H), (*PAPER, 255)); o = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(o); h = sum(s[1] * 1.35 for s in lines); y = (H - h) / 2
        for j, (s, size, w, col) in enumerate(lines): u = ease((k - 6 * j) / 12) * ease((n - k) / 8); T(d, (W / 2, y + 14 * (1 - u)), s, size, w, (*col, int(255 * u)), anchor="ma"); y += size * 1.35
        im.alpha_composite(o); out.put(im)

def cold(out):
    """Open on the fall: frames of the later topple, before any explanation."""
    P = frames("s07_topple")[44:]; L = [(0, "The robot's tower falls."), (30, "The agent works out why."), (58, "Then it rewrites its own code.")]
    for i, p in enumerate(P + [P[-1]] * 26):
        im = base(p); o = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(o)
        for j, (t, txt) in enumerate(L): u = ease((i - t) / 9); T(d, (1096, 150 + 86 * j + 12 * (1 - u)), txt, 54, 750, (*INK, int(255 * u)))
        im.alpha_composite(o); foot(im); out.put(im)
def farm(out):
    """Twenty-four logged hidden-seed episodes, one per arm."""
    P = frames("s12_farm"); I = json.load(open("renders/farm/index.json")); n, k = len(I), sum(e["success"] for e in I)
    for i, p in enumerate(P + [P[-1]] * 50):
        im = base(p); o = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(o); u, v = ease((i - 84) / 14), ease((i - 128) / 12)
        T(d, (90, 60), f"{n} hidden-seed runs at once.", 62, 700, (*INK, int(255 * u))); T(d, (90, 138), f"{k} solved. {n - k} failed.", 62, 700, (*INK, int(255 * v)))
        im.alpha_composite(o); T(ImageDraw.Draw(im), (90, 1034), "SIMULATION, sped up. A random draw of logged runs by a small model, Claude Haiku 5.5, with the full harness.", 22, 450, INK); out.put(im)

NAMES = dict(one_shot="One program, no feedback", kernel="+ persistent kernel", skills="+ skill library", tuned="+ tuned constants", verifier="+ verifier", rollback="+ rollback", full="+ failure memory")
def ladder(out, model="claude-haiku-5-5", n=250):
    A = json.load(open("results/summary.json"))[model]["arms"]; hs = [h for h in NAMES if h in A]; x0, x1 = 640, 1640
    for k in range(n):
        im = Image.new("RGBA", (W, H), (*PAPER, 255)); d = ImageDraw.Draw(im); T(d, (90, 70), "What each harness part adds", 60, 700); T(d, (90, 150), f"Tasks solved on hidden seeds by a small model, Claude Haiku 5.5. {A[hs[0]]['episodes']} episodes per row. Bars are 95% intervals.", 27, 450, MUT)
        for g in range(0, 101, 25): x = x0 + (x1 - x0) * g / 100; d.line((x, 235, x, 925), fill=(224, 223, 218), width=2); T(d, (x, 938), f"{g}%", 24, 450, MUT, anchor="ma")
        for i, h in enumerate(hs):
            u = ease((k - 12 - 11 * i) / 14); y = 285 + 96 * i
            if u <= 0: continue
            a = A[h]; X = lambda p: x0 + (x1 - x0) * p; p = a["pass_at_1"] * u; lo, hi = a["pass_at_1_ci"]; T(d, (600, y), NAMES[h], 31, 600 if h == "full" else 500, INK, anchor="rm")  # noqa: E731
            if u > .98: d.line((X(lo), y, X(hi), y), fill=(168, 190, 236), width=12)
            d.ellipse((X(p) - 15, y - 15, X(p) + 15, y + 15), fill=HOT, outline=PAPER, width=3)
            if u > .98: T(d, (1720, y), f"{100 * p:.0f}%", 38, 700, INK, anchor="lm")
        v = ease((k - 118) / 14); O = json.load(open("results/summary.json")).get("claude-opus-5-6", {}).get("arms", {})
        if O and v > 0: a, b = O["one_shot"], O["full"]; T(d, (90, 978), f"Claude Opus 5.6: {a['solved']} of {a['episodes']} with one program, {b['solved']} of {b['episodes']} with the full harness.", 33, 650, (*INK, int(255 * v)))
        T(d, (90, 1034), "SIMULATION. Verifier and rollback read simulator state, so those rows are the privileged setting.", 22, 450, MUT); out.put(im)

def main():
    out = Out(sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "renders/demo.mp4")
    cold(out)
    shot(out, "s01_intro", [(8, "say", ["“Build a tower of three bricks: green at", "the bottom, blue in the middle, yellow", "on top. Someone may knock it while", "you work.”"])], ["A language model", "drives this arm."], hold=15)
    shot(out, "s02_stack", [(0, "code", ['goal("on(blue, green)",', '     "on(yellow, blue)")', 'put_on("blue", "green")', 'check("on(blue, green)")', 'save("blue_on_green")']), (118, "check", True, "on(blue, green)", "blue is 1 mm off green's centre")], ["It writes code.", "Checks decide."])
    shot(out, "s03_knock", [(0, "code", ['put_on("yellow", "blue")'])], ["Then someone", "knocks the tower."])
    shot(out, "s04_wrong", [(0, "code", ['put_on("yellow", "blue")']), (40, "check", False, "on(blue, green)", "blue is 56 mm off green's centre"), (52, "check", True, "on(yellow, blue)", "yellow is 4 mm off blue's centre")], ["The check catches it."], note=(34, 999, "56 mm sideways"))
    shot(out, "s05_rewind", [(0, "code", ['rollback("blue_on_green")'])], None, rewind=True, at=9)
    shot(out, "s06_again", [(0, "say", ["“…this looks like an outside knock", "rather than a bad placement.”"]), (16, "code", ["# set yellow aside, restack blue", 'put_on("blue", "green")'])], ["The agent", "works out why."])
    shot(out, "s07_topple", [(0, "code", ['put_on("yellow", "blue")']), (100, "check", False, "upright(yellow)", "yellow is tilted 90 deg")], ["Second try:", "blue sits 15 mm off."], hold=14, note=(6, 58, "15 mm off"))
    shot(out, "s08_rewind", [(0, "code", ['rollback("restacked")'])], None, rewind=True, at=9)
    shot(out, "s09_centre", [(0, "say", ["“…put_on looks for the base while", "the arm partly hides it.”"]), (10, "code", ["def put_on(name, base):", "    r = pick(name)", "    robot.stow()   # look unobstructed", "    b = look().get(base)", "    return place(b.x, b.y,", "                 b.z + BRICK, b.yaw)"])], ["So it rewrites", "its own skill."], hold=30)
    shot(out, "s10_yellow", [(0, "check", True, "on(blue, green)", "blue is 1 mm off green's centre"), (14, "code", ['save("centred")', 'put_on("yellow", "blue")'])], ["Third try."])
    shot(out, "s11_final", [(6, "check", True, "on(blue, green)", "blue is 1 mm off green's centre"), (16, "check", True, "on(yellow, blue)", "yellow is 2 mm off blue's centre"), (26, "check", True, "upright(yellow)", "yellow is tilted 0 deg")], ["Verified.", "Then it says done."], hold=20)
    if frames("s12_farm"): farm(out)
    if Path("results/summary.json").exists(): ladder(out)
    card(out, [("Verifier-first robot use", 84, 700, INK), ("The model writes the program. The harness checks the world.", 38, 450, MUT), ("Rishi Madduluri", 34, 600, INK)], 100); out.close()
if __name__ == "__main__": main()
