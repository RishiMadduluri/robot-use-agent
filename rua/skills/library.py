# Skill library. This source is executed inside the agent's kernel, so the agent can read it (source("pick")),
# redefine any function, or change the constants in P. Every skill returns a Result: truthy if it worked, with
# .code and .detail when it did not.

def look():
    """Fold the arm away and return {name: Obj} for everything the camera sees."""
    robot.stow()
    return {o.name: o for o in robot.observe()}

def clearance(objs, name, x, y, yaw):
    """Smallest distance from the open jaws to any other object, for a grasp at (x, y) with this yaw."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); best = 1.0
    for o in objs.values():
        if o.name in (name, "pad") or o.kind == "bowl": continue
        for reach in (-0.026, 0.012 + P["open"] / 2, P["open"] - 0.004):           # fixed jaw, moving jaw at grasp and fully open
            best = min(best, math.hypot(x + c * reach - o.x, y + s * reach - o.y) - 0.022)
    return best

def grasp_yaw(objs, o):
    """Of the four jaw directions that fit a square brick, the one with most room, then least wrist travel."""
    now = robot.state().yaw
    def score(y): return min(clearance(objs, o.name, o.x, o.y, y), 0.02) * 1000 - abs((y - now + 180) % 360 - 180) * 0.02
    return max((((o.yaw + k + 180) % 360) - 180 for k in (0, 90, 180, 270)), key=score)

def pick(name, objs=None):
    """Grasp a brick from above and lift it. Remembers how it sits in the jaws."""
    if held.get("name") == name and robot.state().holding: return Result(True, "", f"already holding {name}")
    objs = objs or look()
    if name not in objs: return Result(False, "NOT_VISIBLE", f"{name} is not visible; seen: {sorted(objs)}")
    o = objs[name]; yaw = grasp_yaw(objs, o); c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    x, y = o.x - c * P["shift"], o.y - s * P["shift"]                                # open the fixed jaw a little off the brick
    robot.grip(P["open"])
    r = robot.move(x, y, o.z + P["above"], yaw, speed=P["speed"])
    if not r: return r
    r = robot.move(x, y, o.z + P["depth"], yaw, speed=P["slow"], line=True)
    if not r and r.code == "UNREACHABLE": return r
    g = robot.grip(0.010, squeeze=P["squeeze"])
    robot.move(x, y, o.z + P["above"], yaw, speed=P["slow"], line=True)
    st = robot.state()
    if not st.holding: return Result(False, "GRASP_EMPTY", f"closed on nothing (jaw width {st.gap*1000:.0f} mm); {name} was seen at ({o.x:.3f}, {o.y:.3f}, z {o.z:.3f})")
    held.update(name=name, yaw=yaw - o.yaw)
    return Result(True, "", f"holding {name}")

def place(x, y, z, yaw=0.0):
    """Set the held brick down with its centre at (x, y, z) and its sides at `yaw`, then back off."""
    options = [((yaw + held.get("yaw", 0) + k + 180) % 360) - 180 for k in (0, 90, 180, 270)]; now = robot.state().yaw
    jaw = min(options, key=lambda a: abs((a - now + 180) % 360 - 180))
    r = robot.move(x, y, z + P["above"], jaw, speed=P["speed"])
    if not r: return r
    r = robot.move(x, y, z + P["release"], jaw, speed=P["slow"], line=True)
    if not r and r.code == "UNREACHABLE": return r
    if not robot.state().holding: return Result(False, "DROPPED", f"lost {held.get('name')} on the way")
    robot.grip(P["let_go"], speed=0.05)
    robot.move(x, y, z + P["above"], jaw, speed=P["slow"], line=True)
    held.clear()
    return Result(True, "", f"released at ({x:.3f}, {y:.3f}, {z:.3f})")

def put_on(name, base):
    """Stack one brick on another."""
    r = pick(name)
    if not r: return r
    objs = {o.name: o for o in robot.observe()}; b = objs.get(base) or look().get(base)       # look again: the base may have moved
    if b is None: return Result(False, "NOT_VISIBLE", f"{base} is not visible")
    return place(b.x, b.y, b.z + BRICK, b.yaw)

def put_at(name, x, y, yaw=0.0):
    """Put a brick on the table at (x, y)."""
    r = pick(name)
    return place(x, y, TABLE_Z + BRICK / 2, yaw) if r else r

def put_on_pad(name):
    """Put a brick on the white pad."""
    p = look().get("pad")
    return put_at(name, p.x, p.y) if p else Result(False, "NOT_VISIBLE", "no pad visible")

def drop_in_bowl(name):
    """Drop a brick into the red bowl."""
    objs = look()
    if "bowl" not in objs: return Result(False, "NOT_VISIBLE", "no bowl visible")
    b = objs["bowl"]; r = pick(name, objs)
    if not r: return r
    r = robot.move(b.x, b.y, TABLE_Z + P["bowl"], robot.state().yaw, speed=P["speed"])
    if not r:                                                                    # the far side of the bowl can be out of reach: aim nearer
        r = robot.move(b.x * 0.92, b.y * 0.92, TABLE_Z + P["bowl"], robot.state().yaw, speed=P["speed"])
        if not r: return r
    if not robot.state().holding: return Result(False, "DROPPED", f"lost {name} on the way")
    robot.grip(P["let_go"] + 0.01); robot.wait(0.3); held.clear()
    return Result(True, "", f"{name} released over the bowl")
