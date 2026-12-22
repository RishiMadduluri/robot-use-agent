"""The hero run for the browser: light meshes, motion, and the transcript with check results placed in time.  python web/build_data.py -> web/data.json"""
import base64, json, re
import numpy as np
H, L = np.load("blender/hero.npz"), np.load("web/lite.npz"); b = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()  # noqa: E731
e = next(e for e in map(json.loads, open("runs/hero.jsonl")) if e["task"] == "knocked_tower" and e["seed"] == 3 and e["harness"] == "full"); STEP = 2; T = np.arange(0, len(H["pos"]), STEP); parts = []
for i, (n, m) in enumerate(zip(H["names"], H["mats"])):
    V = L[f"v{i}"]; s = float(np.abs(V).max()) / 32767; n, m = str(n), str(m); parts.append(dict(mat=m if m in ("green", "blue", "yellow") else "servo" if "sts3215" in n else "arm", brick="|brick|" in n, name=n.split("|")[0], scale=s, v=b(np.round(V / s).astype("<i2")), f=b(L[f"f{i}"].astype("<u2"))))
turns, start = [], 0
for t in e["transcript"]:
    at = lambda s: int(start + (s - t["robot_s"][0]) * 30)  # noqa: E731
    text = re.sub(r"```python.*?```", "", t["reply"], flags=re.S).strip(); ev = [dict(t=min(at(s), t["frame"]), kind=k, ok=x["ok"], name=x.get("check") or x.get("name"), detail=re.sub(r" \(dx.*", "", x.get("detail", ""))) for s, k, x in t["log"] if k in ("check", "save", "rollback")]
    turns.append(dict(start=start, end=t["frame"], text=text, code=t["code"].strip(), events=ev)); start = t["frame"]
d = dict(step=STEP, n=len(T), hz=30, table=float(H["table"]), parts=parts, pos=b(np.round(H["pos"][T] * 20000).astype("<i2")), quat=b(np.round(H["quat"][T] * 32767).astype("<i2")), turns=turns, marks=[dict(t=708, label="knocked", ok=False), dict(t=917, label="rollback", ok=True), dict(t=1065, label="knocked", ok=False), dict(t=2016, label="topples", ok=False), dict(t=2094, label="rollback", ok=True), dict(t=3047, label="verified", ok=True)])
s = json.dumps(d); open("web/data.json", "w").write(s); print(len(s) // 1024, "KB", [(t["start"], t["end"], len(t["events"])) for t in turns])
