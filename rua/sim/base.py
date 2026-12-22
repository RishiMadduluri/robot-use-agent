"""The simulator contract. Everything above this file is simulator-agnostic.

A backend supplies sensors, joint commands, kinematics, and exact save/restore. `truth()` is privileged: only the
verifier and the grader may call it. The agent's kernel runs in another process and never holds a backend object.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Protocol, Any
import numpy as np

COLORS = ("green", "blue", "yellow", "orange")

@dataclass
class ObjectSpec:
    name: str
    xy: tuple[float, float]
    yaw: float = 0.0                 # degrees
    on: str | None = None            # starts stacked on this object

@dataclass
class Physics:
    """Hidden per-seed physics. The agent is never told these."""
    friction: float = 1.0
    mass: float = 0.018
    gain: tuple[float, ...] = (1.0,) * 5      # servo stiffness multipliers
    joint_bias: tuple[float, ...] = (0.0,) * 5  # encoder calibration error, degrees
    depth_noise: float = 0.001
    cam_bias: tuple[float, float] = (0.0, 0.0)  # hand-eye error, metres
    grip: float = 1.0                # jaw force multiplier

@dataclass
class Event:
    """A disturbance: when `trigger` is first lifted, `target` jumps by dxy and dyaw (and lands on the table if `fall`)."""
    trigger: str
    target: str
    dxy: tuple[float, float]
    dyaw: float = 0.0
    fall: bool = False

@dataclass
class SceneSpec:
    objects: list[ObjectSpec]
    bowl: tuple[float, float] | None = None
    pad: tuple[float, float] | None = None
    physics: Physics = field(default_factory=Physics)
    events: list[Event] = field(default_factory=list)

@dataclass
class Truth:
    pos: dict[str, np.ndarray]
    quat: dict[str, np.ndarray]
    vel: dict[str, float]
    touching_gripper: dict[str, bool]
    bowl: tuple[float, float] | None
    pad: tuple[float, float] | None
    table_z: float
    brick: float
    bowl_radius: float
    bowl_height: float

class SimBackend(Protocol):
    name: str
    dt: float                                   # control period, seconds
    table_z: float
    brick: float
    def reset(self, scene: SceneSpec, seed: int) -> None: ...
    def command(self, q: np.ndarray) -> None: ...       # one control tick; q = 5 joint angles (rad) + jaw gap (m)
    def proprio(self) -> np.ndarray: ...                # measured 5 joint angles + jaw gap
    def rgbd(self) -> tuple[np.ndarray, np.ndarray, dict]: ...
    def ik(self, xyz, yaw: float, seed_q=None, near: bool = False) -> tuple[np.ndarray, float, float, float]: ...   # q, position error (m), tilt, yaw error (deg)
    def feedforward(self, q, qd) -> np.ndarray: ...     # servo offset that cancels gravity and lag; zeros are fine
    def fk(self, q) -> tuple[np.ndarray, float]: ...    # tool centre and jaw yaw
    def save(self) -> Any: ...
    def load(self, state: Any) -> None: ...
    def truth(self) -> Truth: ...
    def render(self, camera: str = "front", size=(480, 640)) -> np.ndarray: ...
