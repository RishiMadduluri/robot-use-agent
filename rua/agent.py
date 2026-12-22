"""The agent loop: a model writes Python cells, the kernel runs them, and the harness decides what comes back."""
from __future__ import annotations
import json, re, time
from dataclasses import dataclass, replace
from pathlib import Path
import numpy as np
from .kernel import Kernel
from .robot import Robot, OutOfTime
from . import verify

HERE = Path(__file__).parent
DEFAULT = dict(open=.055, above=.06, depth=0., shift=.004, squeeze=.012, speed=1.2, slow=.7, release=.003, let_go=.05, bowl=.09)     # my first guess, before any tuning

@dataclass(frozen=True)
class Harness:
    name: str
    kernel: bool = True            # several turns in a persistent kernel; off = one program, run once
    skills: bool = True
    tuned: bool = True
    verifier: bool = True
    rollback: bool = True
    memory: bool = True
    vlm: bool = False
    policy: bool = False
    turns: int = 10

FULL = Harness("full")
LADDER = [Harness("one_shot", False, False, False, False, False, False), Harness("kernel", True, False, False, False, False, False), Harness("skills", True, True, False, False, False, False),
          Harness("tuned", True, True, True, False, False, False), Harness("verifier", True, True, True, True, False, False), Harness("rollback", True, True, True, True, True, False), FULL]
VARIANTS = {h.name: h for h in LADDER} | {"full_vlm": replace(FULL, name="full_vlm", vlm=True), "full_policy": replace(FULL, name="full_policy", policy=True)}

API = '''You control a real-time robot arm by writing Python. The arm is a 5-joint SO-101 with a parallel jaw on a table.

FRAME. Metres and degrees, robot base frame: +x away from the robot, +y to its left, +z up. The table top is at z = TABLE_Z. Bricks are cubes with side BRICK = 0.032 m. Comfortable reach over the table: x 0.15 to 0.31, y -0.14 to 0.15. Above z = 0.10 the gripper tilts, so keep moves low. The bowl's rim is 4.5 cm high.

ROBOT. Every call returns a typed record with .ok, .code and .detail, and is truthy when it worked.
  robot.observe() -> [Obj(name, kind, x, y, z, yaw, visible)]   what the overhead RGB-D camera sees now: bricks (x, y, z is the centre), "bowl", "pad". The arm can block the view, and a brick under another is hidden.
  robot.stow()                                   fold the arm out of the camera's view (keeps hold of a brick)
  robot.move(x, y, z, yaw=0, speed=1.2, line=False)   point between the jaw tips goes to (x, y, z), pointing down; jaws close along direction yaw. line=True is a straight path. Codes: UNREACHABLE, BLOCKED.
  robot.grip(gap, squeeze=0.012)                 open or close the jaws to a gap in metres (0.007 to 0.087). Closing stops on contact. Returns .width and .holding
  robot.state()                                  .x .y .z .yaw .gap .holding .time_left
  robot.wait(seconds)
The fixed jaw is on the -yaw side and the moving jaw swings open on the +yaw side. To grasp at yaw a, a jaw gap of 0.055 and a tool point 4 mm toward the fixed jaw side works.
'''
SKILLS = '''
SKILLS. A library is loaded in your kernel. It is ordinary code: read it with source("pick"), redefine any function, or change constants in the dict P. Skills return Result(ok, code, detail).
  look() -> {name: Obj}        pick(name)        place(x, y, z, yaw=0)  (z = brick centre)
  put_on(name, base)           put_at(name, x, y, yaw=0)        put_on_pad(name)        drop_in_bowl(name)
A skill's ok means only that its motions ran, not that the task is achieved.
'''
VERIFY = '''
VERIFIER. Programmatic checks on the simulator's state, with measured evidence:
  check("on(a, b)")  check("in_bowl(a)")  check("on_pad(a)")  check("at(a, x, y, tol_mm)")  check("held(a, min_height_mm)")  check("yaw(a, deg, tol_deg)")  check("upright(a)")
Before moving, translate the instruction into checks and declare them: goal("on(green, blue)", ...). Include every constraint the instruction states. done() is refused while a declared goal fails.
'''
ROLL = '''
ROLLBACK. save("name") snapshots the whole world and rollback("name") restores it. Save after each verified step; when a check fails, roll back to the last good state and try something different, not the same thing again.
  tune(fn, {"depth": (-0.008, 0.008)}, score=None, tries=8)   if a structure is right but the numbers are off, search constants in P for which fn() succeeds. Every try starts from the current state, which is restored at the end.
'''
VLM = '''
SECOND OPINION. second_opinion("question") asks a vision model about the current camera image. It is often wrong: never let it overrule a check.
'''
POLICY = '''
LEARNED SKILL. act_brick_to_bowl() runs a neural policy trained on 50 real demos: camera images in, joint commands out. It only knows how to move the green brick to the bowl, and works best with the brick at x 0.21-0.33, y -0.10-0.00 and yaw within 15 degrees. It may fail: verify it, and fall back to scripted skills.
'''

def system_prompt(h: Harness):
    s = API + (SKILLS if h.skills else "") + (VERIFY if h.verifier else "") + (ROLL if h.rollback else "") + (VLM if h.vlm else "") + (POLICY if h.policy else "")
    if h.kernel: s += f'\nHOW TO WORK. Each reply: one or two sentences of reasoning, then exactly one ```python block. The block runs in a persistent kernel (variables and functions stay) and you see what it prints. You have at most {h.turns} turns. Call done() in a block when the task is finished. Print what you need to see. Imports allowed: math, numpy and simple standard modules (itertools, functools, collections, dataclasses, random, copy). No file, network or introspection access.'
    else: s += '\nHOW TO WORK. Reply with one ```python block: a complete program that does the whole task. It runs once and you get no second turn, so let the program sense and react for itself. Imports allowed: math, numpy and simple standard modules (itertools, functools, collections, dataclasses, random, copy). No file, network or introspection access.'
    return s

def code_of(reply): m = re.findall(r"```(?:python|py)?\s*\n(.*?)```", reply, re.S); return "\n".join(m[:1]) if m else ""

def recall(memory, codes):
    """Lessons whose failure signature fired this turn."""
    return [m for m in memory if m["code"] in codes][:4]

def run_episode(inst, h: Harness, sim, llm_factory, tuned=None, memory=(), rep=0, record=False, vlm_factory=None, policy=None):
    """One attempt at one task instance. Returns a plain dict; `success` comes from the grader only."""
    t0 = time.time(); sim.trace = [] if record else None; sim.reset(inst.scene, 1000 * inst.seed + rep); robot = Robot(sim); robot.begin(); st = dict(goal=[], done=False, note=""); turns = []; cost_vlm = [0.]; held = {}
    def handle(name, a, kw):
        if name == "goal":
            if len(a) == 1 and isinstance(a[0], (list, tuple)): a = tuple(a[0])
            r = [verify.evaluate(sim.truth(), e) for e in a]; st["goal"] = list(a); return dict(ok=True, code="", detail="declared; now: " + "; ".join(f"{e}: {'pass' if ok else 'fail'}" for e, (ok, _) in zip(a, r)))
        if name == "done":
            if h.verifier:
                if not st["goal"]: return dict(ok=False, code="NO_GOAL", detail="declare goal(...) first")
                robot.wait(.5); bad = [(e, w) for e, (ok, w) in ((e, verify.evaluate(sim.truth(), e)) for e in st["goal"]) if not ok]
                if bad: robot._note("done", dict(ok=False, code="GOAL_UNMET")); print("", end=""); return dict(ok=False, code="GOAL_UNMET", detail="; ".join(f"{e} fails: {w}" for e, w in bad))
            st.update(done=True, note=a[0] if a else ""); return dict(ok=True, code="", detail="finished")
        if name == "save": held[a[0]] = a[1]; return robot.save(a[0])
        if name == "rollback": return dict(robot.rollback(*a), held=held.get(a[0]))
        if name == "second_opinion": r, c = vlm_factory(sim.render("front"), a[0]); cost_vlm[0] += c; return dict(ok=True, code="", detail=r)
        if name == "policy": return policy(robot, sim, *a)
        if name in ("move", "grip", "stow", "wait", "state", "observe", "check"): return getattr(robot, name)(*a, **kw)
        raise ValueError(f"unknown call {name}")
    tools = (["check"] if h.verifier else []) + (["save", "tune"] if h.rollback else []) + (["second_opinion"] if h.vlm else []) + (["policy"] if h.policy else [])
    k = Kernel(handle, h.skills, dict(TABLE_Z=sim.table_z, BRICK=sim.brick), dict(DEFAULT, **(tuned or {})) if h.tuned else DEFAULT, tools); llm = llm_factory(system_prompt(h)); msg = f"TASK: {inst.task.text}"; error = None
    try:
        for i in range(h.turns if h.kernel else 1):
            tl = time.time(); reply = llm.ask(msg); think = time.time() - tl; code = code_of(reply); n = len(robot.log); r0 = robot.used
            if not code: out, err = "", "No python block found."
            else: out, err = k.run(code)
            if not h.kernel and (not code or (err and err.startswith(("Refused", "SyntaxError")))):                       # nothing ran, so the single shot is still unused
                for _ in range(2):
                    reply = llm.ask(f"Nothing was executed. {err} Send the corrected complete program."); code = code_of(reply); out, err = k.run(code) if code else ("", "No python block found.")
                    if code and not (err and err.startswith(("Refused", "SyntaxError"))): break
            codes = [r["code"] for _, _, r in robot.log[n:] if r["code"]] + re.findall(r"code='([A-Z_]+)'", out); codes = list(dict.fromkeys(codes)); hints = recall(memory, codes) if h.memory else []
            out = out if len(out) < 3500 else out[:2200] + "\n...\n" + out[-1200:]
            turns.append(dict(reply=reply, code=code, out=out, err=err, codes=codes, hints=[x["remedy"] for x in hints], think_s=round(think, 1), robot_s=[round(r0, 2), round(robot.used, 2)], log=robot.log[n:], frame=len(sim.trace) if record else None))
            if st["done"] or robot.used >= robot.budget or not h.kernel: break
            msg = (out or "(nothing printed)") + (f"\nERROR: {err}" if err else "") + ("\nLESSONS from past failures like this:\n" + "\n".join(f"- [{x['code']}] {x['remedy']}" for x in hints) if hints else "") + f"\n[{h.turns - i - 1} turns left, {robot.budget - robot.used:.0f} s of robot time left]"
    except (RuntimeError, OutOfTime) as e: error = f"{type(e).__name__}: {e}"
    finally: k.close(); llm.close()
    robot.budget = 1e9; robot.wait(1.); grade = [(e, *verify.evaluate(sim.truth(), e)) for e in inst.goal]
    claimed = bool(st["done"]) if h.kernel else True
    return dict(task=inst.task.name, tier=inst.task.tier, seed=inst.seed, split=inst.split, rep=rep, harness=h.name, model=llm.model, success=all(g[1] for g in grade), claimed=claimed, grade=grade, declared=st["goal"], cost=llm.cost + cost_vlm[0], tokens=llm.tokens, turns=len(turns), trips=k.trips, robot_s=round(robot.used, 1), wall_s=round(time.time() - t0, 1), rollbacks=sum(op == "rollback" and r["ok"] for _, op, r in robot.log), codes=[c for t in turns for c in t["codes"]], error=error, transcript=turns)
