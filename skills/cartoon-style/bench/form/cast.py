"""Cast builder: grandpa / boy / woman from cast.json (MPFB macros, targets, native skin/hair/brows/clothes + procedural beard, glasses, tuft).
build_cast() -> {key: base_object}. Every character is a normal MPFB human + rig; cf_core.apply_genre works on any of them."""
import json
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
from bl_ext.blender_org.mpfb.services.humanservice import HumanService  # noqa: E402
from bl_ext.blender_org.mpfb.services.locationservice import LocationService  # noqa: E402
from bl_ext.blender_org.mpfb.services.targetservice import TargetService  # noqa: E402

import cf_core as C  # noqa: E402
import cf_decal as D  # noqa: E402
import cf_face as F  # noqa: E402
import cf_head as H  # noqa: E402
import cf_parts as P  # noqa: E402
import scene as BS  # noqa: E402  (bench scene: relaxed_pose)

RIG = "default_no_toes"


def _target(base, name, w):
    root = LocationService.get_mpfb_data("targets")
    for ext in (".target.gz", ".target"):
        p = os.path.join(root, name + ext)
        if os.path.exists(p):
            TargetService.load_target(base, p, weight=w, name=name.replace("/", "_"))
            return
    print("MISSING TARGET", name)


def pose(arm):
    for pb in arm.pose.bones:
        pb.location, pb.rotation_quaternion, pb.rotation_euler, pb.scale = (0, 0, 0), (1, 0, 0, 0), (0, 0, 0), (1, 1, 1)
    BS.relaxed_pose(arm)


C.POSE_HOOK = pose


def build_character(spec):
    data = LocationService.get_user_data()
    before = set(bpy.data.objects)
    macro = dict(spec["macro"], cupsize=0.5, firmness=0.5)
    base = HumanService.create_human(mask_helpers=True, detailed_helpers=True, extra_vertex_groups=True, feet_on_ground=True, macro_detail_dict=macro)
    key = spec["key"]
    base.name = key + "_body"
    for t, w in spec["targets"].items():
        _target(base, t, w)
    HumanService.set_character_skin(os.path.join(data, "skins", spec["skin"], spec["skin"] + ".mhmat"), base, skin_type="MAKESKIN")
    arm = HumanService.add_builtin_rig(base, RIG)
    arm.name = key + "_rig"

    def add(kind, name, typ, role, cf):
        o = HumanService.add_mhclo_asset(os.path.join(data, kind, name, name + ".mhclo"), base, asset_type=typ, subdiv_levels=0)
        o["cs_role"], o["cf_role"] = role, cf
        o.name = "%s_%s" % (key, cf)
        return o
    base["cs_role"], base["cf_role"], base["cs_noselfshadow"] = "skin", "skin", 1
    base["cf_bucket"], base["cf_iris"], base["cf_brow_rgb"], base["cf_key"] = spec["bucket"], spec["iris"], spec["brow_rgb"], key
    base["cf_mod"] = json.dumps(spec.get("mod", {}))
    eyes = add("eyes", "high-poly", "Eyes", "eye", "eyes")
    for (kind, name), role in zip(spec["clothes"], ("cloth", "shoe")):
        add(kind, name, "Clothes", role, role)
    hair = add("hair", spec["hair"]["asset"], "Hair", "hair", "hair")
    add("eyebrows", spec["eyebrows"], "Eyebrows", "brow", "native_brow")
    bpy.context.view_layer.update()
    C.ensure_rest0(arm)
    L = C.landmarks(base, arm, eyes)
    C._store(base, L)
    P.tint_hair(hair, key, spec["hair"]["rgb"])
    col = spec.get("colours", {})
    base["cs_ovr"] = json.dumps(dict({"detail": 0.12}, **({"colour": col["skin"]} if "skin" in col else {})))   # clean flat skin; per-character colour survives every style
    if "hair" in col:
        hair["cs_ovr"] = json.dumps({"colour": col["hair"], "detail": 0.6})
    if "brow" in col:
        base["cf_brow_ovr"] = json.dumps({"colour": col["brow"]})
    if spec["hair"].get("bald_crown"):
        print(key, "crown faces cut:", P.cut_crown(hair, L))
    print(key, "smooth_face (max move, verts):", H.smooth_face(base))
    F.mark_landmarks(base)
    H.add_proxy(base)
    if spec.get("beard"):
        P.make_beard(base, arm, L, col.get("beard", "#C4C2BE"))
    hair["cs_noselfshadow"] = 1   # hair / glasses / tuft do not block the key light: a big haircut must not put the whole face in shadow
    if spec.get("glasses"):
        P.make_glasses(base, L)["cs_noselfshadow"] = 1
    if spec.get("tuft"):
        zt = max(c[2] for c in (hair.matrix_world @ __import__("mathutils").Vector(v) for v in hair.bound_box))
        P.make_tuft(base, L, zt - 0.0, spec["tuft"])["cs_noselfshadow"] = 1
    D.build_decal(base, eyes)
    F.load_expressions(base, spec["expr_race"])
    root = bpy.data.objects.new("char_" + key, None)
    bpy.context.scene.collection.objects.link(root)
    for o in set(bpy.data.objects) - before - {root}:
        if o.parent is None:
            o.parent = root
    root.location.x = spec["x"]
    bpy.context.view_layer.update()
    pose(arm)
    C.apply_genre(base, "realistic")
    return base


def build_cast(only=None):
    spec = json.load(open(os.path.join(HERE, "cast.json")))
    out = {}
    for ch in spec["characters"]:
        if only and ch["key"] not in only:
            continue
        out[ch["key"]] = build_character(ch)
    return out
