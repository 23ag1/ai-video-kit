"""Genre presets = explicit proportion rules. Pure data, no bpy. resolve(genre, bucket) -> flat dict used by cf_core.apply_genre.
Natural MPFB adult is ~7.5 heads. 'heads' is the TARGET (floor to chin / head height + 1); body factors are solved to hit it.
Bucket: child | adult | elder (elder = adult proportions + shorter neck/rounder back rules can be added per genre).
All factors are relative to the character's own MPFB shape, so the same preset works on any MPFB human."""

IDENT = dict(hs=1.0, hw=1.0, hd=1.0, hh=1.0, sq=0.0, cheek=0.0, heads=None, leg_bias=1.0, torso_bias=1.0, neck_len=1.0, neck_w=1.0,
             sh_w=1.0, arm_len=1.0, arm_t=1.0, leg_t=1.0, waist_w=1.0, chest_w=1.0, hip_w=1.0, trunk_d=1.0, hand=1.0, foot=1.0,
             eye_k=1.0, eye_dx=0.0, eye_dz=0.0, nose_k=1.0, ear_k=1.0, ear_in=0.0, iris=0.50, pupil=0.45, expr_gain=1.0,
             brow_w=1.0, brow_t=1.0, brow_gap=1.5, eye_open=0.0, cartoon_eyes=False)

GENRES = {
    "realistic": dict(),
    # mild stylisation: slightly big head and eyes, softened nose/ears, hands and feet a touch larger
    "storybook": dict(
        cartoon_eyes=True, hw=1.0, hd=1.0, hh=1.0, sq=0.0, cheek=0.04,
        hs=dict(child=1.22, adult=1.24, elder=1.24), heads=dict(child=4.3, adult=6.0, elder=5.8),
        leg_bias=1.0, neck_len=0.85, neck_w=1.05, sh_w=1.0, arm_len=0.95, arm_t=1.05, leg_t=1.05, waist_w=1.02, chest_w=1.0, hip_w=1.0, trunk_d=1.0,
        hand=1.15, foot=1.15, eye_k=1.40, eye_dx=0.35, eye_dz=0.30, nose_k=0.78, ear_k=0.90, expr_gain=1.2,
        iris=0.46, pupil=0.50, eye_open=0.55, brow_w=1.0, brow_t=1.0, brow_gap=1.15),
    # rounder, bigger head and eyes, soft forms, short neck and limbs, big hands and feet
    "chunky": dict(
        cartoon_eyes=True, hw=1.10, hd=1.05, hh=0.95, sq=0.0, cheek=0.14,
        hs=dict(child=1.55, adult=1.52, elder=1.52), heads=dict(child=3.3, adult=4.0, elder=3.8),
        leg_bias=0.90, torso_bias=1.0, neck_len=0.45, neck_w=1.25, sh_w=0.92, arm_len=0.85, arm_t=1.30, leg_t=1.30, waist_w=1.28, chest_w=1.15, hip_w=1.15, trunk_d=1.20,
        hand=1.45, foot=1.50, eye_k=1.60, eye_dx=0.70, eye_dz=0.55, nose_k=0.52, ear_k=0.75, ear_in=0.15, expr_gain=1.4,
        iris=0.58, pupil=0.48, eye_open=1.0, brow_w=1.15, brow_t=1.25, brow_gap=0.98),
    # angular, strong shape language: squared head and jaw, V-shaped trunk, narrow hips, long legs, big hands and feet
    "graphic": dict(
        cartoon_eyes=True, hw=0.96, hd=0.94, hh=1.10, sq=0.80, cheek=-0.02,
        hs=dict(child=1.14, adult=1.12, elder=1.12), heads=dict(child=4.7, adult=6.5, elder=6.2),
        leg_bias=1.18, torso_bias=0.95, neck_len=1.0, neck_w=1.18, sh_w=1.35, arm_len=1.08, arm_t=0.92, leg_t=0.92, waist_w=0.80, chest_w=1.28, hip_w=0.82, trunk_d=0.88,
        hand=1.30, foot=1.30, eye_k=1.25, eye_dx=0.25, eye_dz=0.0, nose_k=0.95, ear_k=0.85, expr_gain=1.2,
        iris=0.50, pupil=0.42, eye_open=0.45, brow_w=1.2, brow_t=1.5, brow_gap=1.1),
}


def resolve(genre, bucket="adult"):
    """Flat parameter dict for (genre, age bucket). Dict-valued entries are indexed by bucket."""
    g = dict(IDENT)
    for k, v in GENRES[genre].items():
        g[k] = v[bucket] if isinstance(v, dict) else v
    g["genre"], g["bucket"] = genre, bucket
    return g
