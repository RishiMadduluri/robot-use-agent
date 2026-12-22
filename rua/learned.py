"""The learned skill: an ACT policy trained on 50 real SO-101 demos, run closed loop on rendered camera images."""
import numpy as np
CKPT = "rishimadduluri/act_so101_block_in_bowl"; START = np.array([-6.8, -101.3, 94.3, 57.2, -2.1, 1.7])
W = {}
def _load():
    import torch; torch.set_num_threads(2)
    from lerobot.configs.policies import PreTrainedConfig
    from lerobot.policies import make_pre_post_processors
    from lerobot.policies.act.modeling_act import ACTPolicy
    c = PreTrainedConfig.from_pretrained(CKPT); c.device = "cpu"; W["net"] = ACTPolicy.from_pretrained(CKPT, config=c).eval(); W["pre"], W["post"] = make_pre_post_processors(c, CKPT, preprocessor_overrides={"device_processor": {"device": "cpu"}}); W["torch"] = torch

def guard(device: str, batch: int):
    """Batched ACT on the Mac GPU (MPS) returned joint commands up to 29 degrees off with no error in another project. Allow only the CPU, one observation at a time."""
    if device != "cpu" or batch != 1: raise RuntimeError(f"ACT must run on the CPU with batch size 1, got {device} with batch size {batch}")

def _chunk(state, front, wrist):
    guard(next(W["net"].parameters()).device.type, 1 if np.ndim(state) == 1 else len(state))
    t = W["torch"]; im = lambda a: t.from_numpy(a).permute(2, 0, 1)[None].float() / 255  # noqa: E731
    with t.inference_mode(): return W["post"](W["net"].predict_action_chunk(W["pre"]({"observation.state": t.from_numpy(state)[None], "observation.images.front": im(front), "observation.images.wrist": im(wrist)})))[0].float().numpy()

def run_policy(robot, sim, seconds=16.):
    """Go to the demos' start pose, then follow the policy. ok means it ran, not that it worked."""
    if "net" not in W: _load()
    q, g = sim.policy_action(START); robot.stow(); robot.grip(.02); robot._go(q, 1.2); robot._tick(q, g); robot._settle(.5); hist = [sim.d.qpos.copy()]; plan = []
    for _ in range(int(min(float(seconds), 20) / sim.dt)):
        if not plan: plan = list(_chunk(*sim.policy_obs(hist)))
        q, g = sim.policy_action(plan.pop(0)); sim.command(np.r_[q + sim.bias, g]); robot.used += sim.dt; robot.q, robot.gap = q, g; hist = hist[-6:] + [sim.d.qpos.copy()]        # raw servo targets, as on the real arm
        if robot.used > robot.budget: break
    robot.q = sim.proprio()[:5].copy(); robot.gap = float(sim.proprio()[5]); robot.i[:] = 0; robot.grip(.06); robot.stow(); return robot._note("policy", dict(ok=True, code="", detail="the policy ran to the end; check the result"))
