"""A persistent Python kernel in its own process. The agent's code runs here and reaches the robot only by message.

The kernel process holds no simulator object, so object ground truth is out of reach by construction. A static guard
also refuses file, network, process and introspection access; every refusal is logged as a tripwire hit.
"""
from __future__ import annotations
import ast, io, math, re, multiprocessing as mp, contextlib, traceback, time, builtins
from pathlib import Path

LIB = Path(__file__).parent / "skills" / "library.py"
IMPORTS = {"cmath", "copy", "time", "typing", "string", "bisect", "enum", "math", "numpy", "itertools", "functools", "collections", "random", "dataclasses", "statistics", "heapq", "re"}
SAFE = "abs all any bool dict divmod enumerate filter float format frozenset int isinstance iter len list map max min next pow print range repr reversed round set slice sorted str sum tuple type zip Exception ValueError RuntimeError KeyError IndexError TypeError StopIteration AssertionError ZeroDivisionError True False None hasattr callable".split()
BANNED = {"eval", "exec", "compile", "open", "input", "locals", "vars", "delattr", "breakpoint", "memoryview", "help", "exit", "quit"}
MODULES = {"sys", "os", "types", "importlib", "builtins", "subprocess", "weakref", "copyreg", "posix"}            # reachable as attributes of allowed modules
PRIVILEGED = re.compile(r"mujoco|\bos\b|\bsys\b|subprocess|socket|pathlib|shutil|ctypes|multiprocessing|inspect|'open'|rua")
NP_BANNED = {"load", "save", "savez", "savez_compressed", "fromfile", "tofile", "memmap", "loadtxt", "savetxt", "genfromtxt", "ctypeslib", "DataSource", "lib", "f2py", "ctypes"}

def guard(code: str) -> str | None:
    """Reason this code may not run, or None."""
    for n in ast.walk(ast.parse(code)):
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            for name in ([n.module or ""] if isinstance(n, ast.ImportFrom) else [a.name for a in n.names]):
                if name not in IMPORTS: return f"import of {name!r} is not allowed"
            if isinstance(n, ast.ImportFrom) and any(a.name in NP_BANNED for a in n.names): return "that numpy function is not allowed"
        if isinstance(n, ast.Attribute) and (n.attr.startswith("_") or n.attr in NP_BANNED | MODULES | {"format_map", "gi_frame", "cr_frame", "tb_frame"}): return f"attribute {n.attr!r} is not allowed"
        if isinstance(n, ast.Name) and (n.id in BANNED or n.id.startswith("__")): return f"{n.id!r} is not allowed"
    return None

class Rec:
    """A typed record: fields as attributes, truthy when `ok`."""
    def __init__(self, ok=True, code="", detail="", **kw): self.__dict__.update(ok=ok, code=code, detail=detail, **kw)
    def __bool__(self): return bool(self.ok)
    def __repr__(self): return "(" + ", ".join(f"{k}={v!r}" for k, v in self.__dict__.items() if not (k in ("code", "detail") and v == "")) + ")"

def _child(conn, skills: bool, const: dict, tuned: dict, tools: list[str], library: str):
    class Move(Rec): ...
    class Grip(Rec): ...
    class State(Rec): ...
    class Obj(Rec): ...
    class Check(Rec): ...
    class Result(Rec): ...
    kinds = dict(move=Move, grip=Grip, state=State, observe=Obj, check=Check)
    def call(name, a, kw):
        conn.send(("call", name, a, kw)); tag, r = conn.recv()
        if tag == "raise": raise RuntimeError(r)
        K = kinds.get(name, Result); return [K(**x) for x in r] if isinstance(r, list) else K(**r) if isinstance(r, dict) else r
    class RobotProxy: ...
    def bind(n): return lambda self, *a, **kw: call(n, a, kw)
    for n in ("move", "grip", "stow", "wait", "state", "observe"): setattr(RobotProxy, n, bind(n))
    src = {}
    def source(name):
        """Print the current source of a skill."""
        print(src.get(name, f"no skill {name!r}; have {sorted(src)}"))
    np = __import__("numpy")
    ns = dict(robot=RobotProxy(), math=math, np=np, held={}, Result=Result, **const)
    if "check" in tools: ns["check"] = lambda e: call("check", (e,), {}); ns["goal"] = lambda *e: call("goal", e, {})
    if "save" in tools: ns["save"] = lambda n="s": call("save", (n, dict(ns["held"])), {})
    if "save" in tools:
        def rollback(n="s"):
            """Restore the whole world, and what the skills remember, to a snapshot."""
            r = call("rollback", (n,), {}); ns["held"].clear(); ns["held"].update(getattr(r, "held", None) or {}); r.__dict__.pop("held", None); return r
        ns["rollback"] = rollback
    if "tune" in tools:
        def tune(fn, bounds, score=None, tries=8):
            """Search P for constants that make fn() work, from the current state. The world is restored afterwards."""
            rng = np.random.default_rng(0); keys = list(bounds); lo, hi = (np.array([bounds[k][i] for k in keys], float) for i in (0, 1)); x = np.array([ns["P"][k] for k in keys], float); sig = .25 * (hi - lo); best = None
            ns["save"]("_tune")
            for i in range(int(min(tries, 20))):
                c = np.clip(x + (rng.normal(0, 1, len(keys)) * sig if i else 0), lo, hi); ns["P"].update(zip(keys, map(float, c)))
                try: r = fn(); s = float(score(r) if score else bool(r))
                except RuntimeError: s = -1e9
                ns["rollback"]("_tune"); better = best is None or s > best
                if better: best, x = s, c
                sig = sig * (1.3 if better else .87)                     # (1+1)-ES step-size rule
                if score is None and best >= 1: break
            ns["P"].update(zip(keys, map(float, x))); return dict(score=best, **{k: round(float(v), 4) for k, v in zip(keys, x)})
        ns["tune"] = tune
    if "second_opinion" in tools: ns["second_opinion"] = lambda q: call("second_opinion", (q,), {})
    if "policy" in tools: ns["act_brick_to_bowl"] = lambda seconds=16: call("policy", (seconds,), {})
    ns["done"] = lambda note="": call("done", (str(note),), {})
    def imp(name, g=None, l=None, fromlist=(), level=0):
        if name.split(".")[0] not in IMPORTS or level: raise ImportError(f"{name} is not available")
        return __import__(name, g, l, fromlist, level)
    def _name(n):
        if not isinstance(n, str) or n.startswith("_") or n in NP_BANNED | MODULES: raise AttributeError(f"{n!r} is not allowed")
        return n
    def safe_getattr(o, n, *d): return getattr(o, _name(n), *d)
    def safe_setattr(o, n, v): return setattr(o, _name(n), v)
    safe = {k: getattr(builtins, k) for k in SAFE if hasattr(builtins, k)}; safe.update(getattr=safe_getattr, setattr=safe_setattr, globals=lambda: {k: v for k, v in ns.items() if not k.startswith('_')}, __import__=imp, __build_class__=builtins.__build_class__); ns["__builtins__"] = safe; ns["__name__"] = "kernel"
    def remember(code):
        for n in ast.parse(code).body:
            if isinstance(n, ast.FunctionDef): src[n.name] = ast.get_source_segment(code, n)
    if skills: ns["P"] = dict(tuned); exec(compile(library, "skills", "exec"), ns); remember(library); ns["source"] = source
    conn.send(("ready", None))
    while True:
        msg = conn.recv()
        if msg[0] == "stop": return
        out = io.StringIO(); err = None
        with contextlib.redirect_stdout(out):
            try:
                tree = ast.parse(msg[1]); last = tree.body.pop() if tree.body and isinstance(tree.body[-1], ast.Expr) else None
                exec(compile(tree, "cell", "exec"), ns); remember(msg[1])
                if last is not None:
                    v = eval(compile(ast.Expression(last.value), "cell", "eval"), ns)
                    if v is not None: print(repr(v))
            except Exception as e:
                tb = [f for f in traceback.extract_tb(e.__traceback__) if f.filename in ("cell", "skills")]; err = f"{type(e).__name__}: {e}" + (f"  (line {tb[-1].lineno} of {tb[-1].filename}, in {tb[-1].name})" if tb else "")
        conn.send(("done", out.getvalue(), err))

class Kernel:
    def __init__(self, handler, skills=True, const=None, tuned=None, tools=(), library=None):
        self.handler = handler; ctx = mp.get_context("spawn"); self.conn, c = ctx.Pipe(); self.p = ctx.Process(target=_child, args=(c, skills, const or {}, tuned or {}, list(tools), library or LIB.read_text()), daemon=True); self.p.start(); self.trips = 0
        assert self._recv(60)[0] == "ready"
    def _recv(self, limit):
        if not self.conn.poll(limit): raise TimeoutError
        return self.conn.recv()
    def run(self, code: str, compute_limit=45.) -> tuple[str, str | None]:
        """Run a cell. `compute_limit` bounds the kernel's own thinking time between robot calls."""
        try: why = guard(code)
        except SyntaxError as e: return "", f"SyntaxError: {e.msg} (line {e.lineno})"
        if why: self.trips += bool(PRIVILEGED.search(why)); return "", f"Refused: {why}. Only the robot API and plain Python are available."
        self.conn.send(("exec", code))
        while True:
            try: m = self._recv(compute_limit)
            except TimeoutError: self.p.kill(); raise RuntimeError("the kernel hung and was stopped") from None
            except EOFError: raise RuntimeError("the kernel process died") from None
            if m[0] == "done": return m[1], m[2]
            try: self.conn.send(("ok", self.handler(m[1], m[2], m[3])))
            except Exception as e: self.conn.send(("raise", f"{type(e).__name__}: {e}"))
    def close(self):
        try: self.conn.send(("stop",)); self.p.join(2)
        except (OSError, BrokenPipeError): pass
        if self.p.is_alive(): self.p.kill()
