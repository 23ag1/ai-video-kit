"""v7 posing by BONE rotation only. A spec maps bone -> ('d', dir) aim the bone's Y axis (minimal arc), ('e', (rx, ry, rz) deg) absolute rotation of the rest orientation (world axes, +rx leans forward, +ry leans to the character's left,
+rz turns to the character's left), ('f', f_dir, p_dir) hand frame (fingers along f, palm normal p). Unspecified bones follow their parent. Extra keys: 'hips_off' (dx, dy, dz in H), 'keys' {hand bone: shape key}.
Character's left = +X (bones '.L'), faces -Y."""
import math

import numpy as np
from mathutils import Euler, Matrix, Vector


def mir(spec):
    out = {}
    for k, v in spec.items():
        k2 = k[:-2] + (".R" if k.endswith(".L") else ".L") if k.endswith((".L", ".R")) else k
        if k == "hips_off":
            out[k] = (-v[0], v[1], v[2])
        elif k == "keys":
            out[k] = {(b[:-2] + (".R" if b.endswith(".L") else ".L")): n for b, n in v.items()}
        elif v[0] == "d":
            out[k2] = ("d", (-v[1][0], v[1][1], v[1][2]))
        elif v[0] == "e":
            out[k2] = ("e", (v[1][0], -v[1][1], -v[1][2]))
        elif v[0] == "f":
            out[k2] = ("f", (-v[1][0], v[1][1], v[1][2]), (-v[2][0], v[2][1], v[2][2]))
    return out


def _frame(f, p, right):
    f = np.asarray(f, float)
    f = f / np.linalg.norm(f)
    p = np.asarray(p, float)
    p = p - f * (f @ p)
    p = p / np.linalg.norm(p)
    th = np.cross(f, p) if right else np.cross(p, f)
    return np.stack([th, p, -f], 1)


class Rig:
    def __init__(self, arm):
        self.arm = arm
        self.H = float(arm["H"])
        self.bones = arm.data.bones
        self.rest = {b.name: b.matrix_local.copy() for b in self.bones}
        self.order = []
        for b in self.bones:
            if b.parent is None:
                self._add(b)
        self.P = {}

    def _add(self, b):
        self.order.append(b.name)
        for c in b.children:
            self._add(c)

    def hand_rest_frame(self, sd):
        ho = bpy_obj(self.arm, "hand_%s" % sd)
        return np.array(ho["hand_f"]), np.array(ho["hand_p"])

    def pose(self, spec):
        arm = self.arm
        self.P = {}
        R = {}
        spec = dict(spec)
        for name in self.order:
            b = self.bones[name]
            rest = self.rest[name]
            par = b.parent.name if b.parent else None
            if par:
                Pp, Rp = self.P[par], R[par]
                head = (Pp @ (self.rest[par].inverted() @ rest)).translation.copy()
            else:
                head, Rp = rest.translation.copy(), Matrix.Identity(3)
            if name == "hips" and "hips_off" in spec:
                head = head + Vector(spec["hips_off"]) * self.H
            if name.startswith("upper_arm.") and ("ik." + name[-1]) in spec:       # 2-bone IK: (attach bone, rest point in H, pole)
                ab, pt, pole = spec["ik." + name[-1]]
                tgt = (self.P[ab] @ self.rest[ab].inverted()) @ (Vector(pt) * self.H)
                el = ik2(head, tgt, self.bone_len(name), self.bone_len("forearm." + name[-1]), Vector(pole))
                spec["upper_arm." + name[-1]] = ("d", tuple(el - head))
                spec["forearm." + name[-1]] = ("d", tuple(tgt - el))
            sp = spec.get(name)
            r3 = rest.to_3x3()
            if sp is None:
                Rabs = Rp
            elif sp[0] == "d":
                y0 = r3.col[1].normalized()
                d = Vector(sp[1]).normalized()
                Rabs = y0.rotation_difference(d).to_matrix()
            elif sp[0] == "e":
                Rabs = Euler([math.radians(a) for a in sp[1]], "XYZ").to_matrix()
            else:                                                       # hand frame
                sd = name[-1]
                f0, p0 = self.hand_rest_frame(sd)
                A = _frame(sp[1], sp[2], sd == "R") @ np.linalg.inv(_frame(f0, p0, sd == "R"))
                Rabs = Matrix(A.tolist())
            M = (Rabs @ r3).to_4x4()
            M.translation = head
            self.P[name] = M
            R[name] = Rabs
            pb = arm.pose.bones[name]
            if par:
                pb.matrix_basis = (self.rest[par].inverted() @ rest).inverted() @ self.P[par].inverted() @ M
            else:
                pb.matrix_basis = rest.inverted() @ M
        for sd in ("L", "R"):                                           # hand finger presets (shape keys)
            ho = bpy_obj(arm, "hand_%s" % sd)
            want = spec.get("keys", {}).get("hand." + sd)
            for kb in ho.data.shape_keys.key_blocks:
                if kb.name != "Basis":
                    kb.value = 1.0 if kb.name == want else 0.0

    def delta(self, bone):
        return self.P[bone] @ self.rest[bone].inverted()

    def world_pt(self, bone, rest_pt):
        """rest-pose armature-space point attached to `bone` -> posed world point."""
        return self.arm.matrix_world @ (self.delta(bone) @ Vector(rest_pt))

    def bone_len(self, name):
        b = self.bones[name]
        return (b.tail_local - b.head_local).length


def bpy_obj(arm, key):
    import bpy
    nm = arm.name.replace("RIG_", "") + "_" + key
    return bpy.data.objects[nm]


def ik2(sh, target, l1, l2, pole):
    sh, target, pole = Vector(sh), Vector(target), Vector(pole)
    d = target - sh
    L = min(d.length, l1 + l2 - 1e-4)
    dn = d.normalized()
    a = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    pp = (pole - dn * pole.dot(dn)).normalized()
    return sh + dn * a + pp * h


# ------------------------------------------------------------------ pose library v7.1 (weight on the LEFT leg = base; mirror with mir())
LEGS_L = {
    "hips": ("e", (0, -4, 4)), "hips_off": (0.05, 0, 0.0),
    "spine": ("e", (0, -2, 0)), "chest": ("e", (-1, 0, -4)), "neck": ("e", (-1, 2, -3)), "head": ("e", (-1, 7, -5)),
    "thigh.L": ("d", (-0.03, 0, -1)), "shin.L": ("d", (-0.01, 0.02, -1)),
    "thigh.R": ("d", (-0.12, -0.28, -1)), "shin.R": ("d", (-0.02, 0.22, -1)), "foot.R": ("d", (-0.12, -0.97, -0.05)),
}
HANG_R = {"upper_arm.R": ("d", (-0.12, -0.06, -1)), "forearm.R": ("d", (-0.02, -0.26, -1)), "hand.R": ("f", (0.03, -0.26, -1), (1, 0, 0))}


def lineup(name):
    if name == "grandpa":                                               # warm open stance: weight on his right leg, wide free leg, chin up; left hand on the belt, right arm loose
        s = dict(LEGS_L)
        s.update({"hips": ("e", (0, -4, 4)), "spine": ("e", (1, -2, 0)), "chest": ("e", (1, 0, -4)), "neck": ("e", (-2, 2, -3)), "head": ("e", (-3, 6, -7)),
                  "thigh.R": ("d", (-0.19, -0.22, -1)), "shin.R": ("d", (0.0, 0.18, -1)), "foot.R": ("d", (-0.22, -0.97, -0.05))})
        s = mir(s)                                                      # v7.2: left hand in the trouser pocket (2-bone IK), right arm relaxed with a bent elbow, arms close to the torso
        s.update({"clavicle.L": ("d", (1, -0.02, -0.12)), "clavicle.R": ("d", (-1, -0.02, -0.12)),
                  "ik.L": ("hips", (0.52, -0.08, 1.80), (0.9, 0.5, 0.0)), "hand.L": ("f", (-0.22, 0.22, -1.0), (-1, 0.1, 0)),
                  "upper_arm.R": ("d", (-0.06, 0.0, -1)), "forearm.R": ("d", (-0.10, -0.42, -0.90)), "hand.R": ("f", (-0.10, -0.40, -0.90), (1, 0.15, 0)),
                  "neck": ("e", (-1, 3, -3)), "head": ("e", (-2, 9, -7))})
        return s
    if name == "neighbour":                                             # weight on the left leg; left hand on the hip
        s = dict(LEGS_L)
        s.update({"hips": ("e", (0, -6, 6)), "chest": ("e", (0, 5, -6)), "head": ("e", (1, 8, -5)), "ik.L": ("hips", (0.47, -0.10, 2.74), (0.9, 0.35, 0.0)),
                  "hand.L": ("f", (-0.55, -0.25, -0.8), (-0.7, 0.45, 0.2))})
        s.update(HANG_R)
        return s
    s = mir(dict(LEGS_L))                                               # kid: upright, weight on the right leg, parallel feet, left hand on the hip, head tilt
    s.update({"thigh.L": ("d", (0.04, -0.20, -1)), "shin.L": ("d", (0.0, 0.16, -1)), "foot.L": ("d", (0.02, -0.99, -0.03)),
              "foot.R": ("d", (-0.02, -0.99, 0.0)),
              "hips": ("e", (0, -3, 2)), "spine": ("e", (0, -1, 0)), "chest": ("e", (-3, 0, -2)), "neck": ("e", (-2, 2, -2)), "head": ("e", (-3, 7, -4))})
    s.update({"ik.L": ("hips", (0.46, -0.06, 1.74), (0.9, 0.4, 0.0)), "hand.L": ("f", (-0.5, -0.5, -0.7), (-0.7, 0.45, 0.2)),
              "upper_arm.R": ("d", (-0.10, 0.0, -1)), "forearm.R": ("d", (-0.02, -0.30, -1)), "hand.R": ("f", (0.0, -0.3, -1), (1, 0, 0))})
    return s


def story(name):
    s = lineup(name)
    s.pop("ik.L", None) if name != "grandpa" else None
    if name == "grandpa":                                               # greeting: right hand up, waving
        s.update({"upper_arm.R": ("d", (-0.65, -0.15, -0.55)), "forearm.R": ("d", (-0.10, -0.20, 1.0)), "hand.R": ("f", (-0.05, -0.2, 1.0), (0, -1, 0)),
                  "head": ("e", (-1, 10, -12)), "keys": {"hand.R": "wave"}})
    elif name == "kid":                                                 # basket held at the chest, both hands on its sides
        s.update({"upper_arm.L": ("d", (0.20, -0.35, -1)), "forearm.L": ("d", (-0.40, -0.90, 0.15)), "hand.L": ("f", (-0.4, -1, 0.1), (-1, 0.3, 0)),
                  "upper_arm.R": ("d", (-0.20, -0.35, -1)), "forearm.R": ("d", (0.40, -0.90, 0.15)), "hand.R": ("f", (0.4, -1, 0.1), (1, 0.3, 0)),
                  "head": ("e", (1, 6, -4)), "keys": {"hand.L": "hold", "hand.R": "hold"}})
    return s
