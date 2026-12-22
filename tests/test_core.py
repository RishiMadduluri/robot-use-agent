"""Fast checks of the parts that would silently corrupt results if they broke."""
import numpy as np, pytest
from rua import tasks, verify
from rua.kernel import Kernel, guard
from rua.robot import Robot
from rua.agent import DEFAULT, recall
from rua.sim.base import SceneSpec, ObjectSpec, Event
from rua.stats import wilson, pass_k, cluster_bootstrap

@pytest.fixture(scope="module")
def sim(): from rua.sim.so101 import SO101; return SO101()

def test_splits_differ_and_seeds_repeat():
    a, b, c = tasks.make("stack", 0, "dev"), tasks.make("stack", 0, "hidden"), tasks.make("stack", 0, "hidden")
    assert a.scene.objects[0].xy != b.scene.objects[0].xy and b.scene == c.scene

@pytest.mark.parametrize("name", list(tasks.TASKS))
def test_no_task_starts_solved(sim, name):
    for s in range(3):
        i = tasks.make(name, s, "dev"); sim.reset(i.scene, 0); r = Robot(sim); r.begin(); r.wait(.5); t = sim.truth()
        assert not all(verify.evaluate(t, e)[0] for e in i.goal), "doing nothing must not count"

def test_save_and_load_are_exact(sim):
    sim.reset(tasks.make("tower", 0, "dev").scene, 0); r = Robot(sim); r.begin(); r.stow(); r.save("a"); r.move(.2, .05, .05); p = sim.d.qpos.copy(); r.rollback("a"); r.move(.2, .05, .05); assert np.array_equal(p, sim.d.qpos)

def test_perception_uses_pixels_and_is_close(sim):
    i = tasks.make("row", 3, "dev"); sim.reset(i.scene, 0); r = Robot(sim); r.begin(); r.stow(); seen = {o["name"]: o for o in r.observe()}; t = sim.truth()
    for n, p in t.pos.items(): assert np.hypot(seen[n]["x"] - p[0], seen[n]["y"] - p[1]) < .006

def test_disturbance_fires_once(sim):
    sim.reset(SceneSpec([ObjectSpec("green", (.24, .0)), ObjectSpec("blue", (.2, .1))], events=[Event("green", "blue", (.03, 0))]), 0); x = sim.truth().pos["blue"][0]
    sim._place("green", .24, 0, 0, .1); sim.command(np.r_[sim.home, .02]); assert abs(sim.truth().pos["blue"][0] - x - .03) < .003; assert sim.fired == [0]

@pytest.mark.parametrize("code", ["import mujoco", "import os", "open('x')", "().__class__", "robot.__dict__", "eval('1')", "np.load('x')", "from numpy import load", "import statistics\nstatistics.sys", "import numpy.lib"])
def test_guard_refuses(code): assert guard(code)

def test_kernel_persists_and_skills_can_be_rewritten():
    calls = []
    def h(name, a, kw): calls.append(name); return dict(ok=True, code="", detail="")
    k = Kernel(h, True, dict(TABLE_Z=0., BRICK=.032), DEFAULT, ("check", "save"))
    try:
        assert k.run("x = 41")[1] is None and k.run("x + 1")[0].strip() == "42"
        assert k.run("def pick(name, objs=None):\n    return Result(False, 'MINE')")[1] is None and "MINE" in k.run("put_on('a', 'b')")[0]       # library code now calls the agent's version
        assert k.run("import os")[1].startswith("Refused") and k.trips == 1 and "ZeroDivisionError" in k.run("1/0")[1]
    finally: k.close()

def test_safe_getattr_blocks_escapes():
    k = Kernel(lambda *a: dict(ok=True), False)
    try: assert "not allowed" in k.run("getattr(robot, '__class__')")[1] and k.run("import cmath, copy\ngetattr(math, 'pi') > 3")[0].strip() == "True"
    finally: k.close()

def test_verifier_rejects_unknown():
    with pytest.raises(ValueError): verify.evaluate(None, "teleport(green)")

def test_stats():
    assert wilson(0, 10)[0] == 0 and abs(wilson(5, 10)[0] - .237) < .01
    assert pass_k([[1, 1, 1], [1, 0, 1]], 1) == pytest.approx(5 / 6) and pass_k([[1, 1, 1], [1, 0, 1]], 3) == .5
    lo, hi = cluster_bootstrap([[1, 1, 1]] * 5 + [[0, 0, 0]] * 5, lambda c: pass_k(c, 1)); assert .1 < lo < .5 < hi < .9

def test_recall(): assert recall([dict(code="A", remedy="x"), dict(code="B", remedy="y")], ["B"])[0]["remedy"] == "y"


def test_learned_policy_refuses_gpu_or_batches():
    import pytest
    from rua.learned import guard
    guard("cpu", 1)
    for d, b in (("mps", 1), ("mps", 8), ("cpu", 8)):
        with pytest.raises(RuntimeError): guard(d, b)


def test_a_perfect_row_does_not_claim_certainty():
    from rua.stats import cluster_bootstrap, pass_k
    lo, hi = cluster_bootstrap([[True]] * 48, lambda c: pass_k(c, 1)); assert .92 < lo < .93 and hi > .999
