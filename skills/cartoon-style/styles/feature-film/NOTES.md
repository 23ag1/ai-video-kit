# feature-film

**Intent.** Face-first big-screen 3D look: every facial feature is geometry (eyeball + glossy cornea in a lid socket, lash-line tube, brow and hair clumps) lit by a soft warm key,
a cool fill and a rim; skin is Principled with subsurface and soft rosy zones. The style does NOT rebuild materials (`shading.model: pbr` keeps the authored ones); it supplies the light rig,
a warm neutral backdrop and a light post.

**Must:** no outlines, no cel steps; soft shadows (key 18 deg); warm key / cool fill / rim; catch-light in the cornea (a cornea-only soft box is added by the head scripts);
friendly resting expression. **Never:** drawn-on features, grey/black skin shadows, glossy plastic skin.

Light: key -42/30 #FFE4C4 soft 18; fill 62/12 0.34; rim 158/34 0.9; ambient 0.32. Post: bloom 0.08, vignette 0.10.
Used by `bench/form/v7/heads_v7.py`. Scores: see the v7 report.

## v7 heads scores (honest, 08.12.2026; refs board = 8-9/10)
grandpa 5, neighbour 5.5, kid 5. Gaps: smooth clay-like skin (no pore/colour richness, weak SSS/rim contrast); weak lip modelling (smile = warp bend, wobbly kid mouth, no cheek-fold shapes, no asymmetry);
hair/beard/brows are procedural clumps (noodle/pebble look, not sculpted flow). All three share one base mesh, so the family resemblance is strong.

## v7.1 (08.12.2026, heads fix round)
Code: bench/form/v7/heads_v7_1.py (heads_v7.py kept as the v7 reference); new helpers in v7_parts.py (solid_mass voxel-union + Taubin, grooves, mass_object, edge_locks, brow_locks, baby_hair); skin_material got k_jaw / sss_ear.
Changes: kid = bigger eyes (0.266 W, gap 0.87 eye), smaller mouth (0.267 W), rounder skull, fuller cheeks, thin short neck, button nose, blush halved; grandpa = beard and side tufts as ONE solid mass each (grooves + tapered edge flames), tapered brow locks, ears -15 %; neighbour = round low puff with finer curls + baby hair, bigger eyes. eye_clear: skin verts inside the eyeball are pushed out to 1.03 R in every shape key (fixes sclera poking through the lower lid in 3/4 and smile views).
Self-scores: grandpa 5, neighbour 6, kid 5.5. Gaps: clay-smooth skin, weak lip detail, procedural clump look of hair/beard.

## v7.2 (08.12.2026, heads round 2)
Code: bench/form/v7/heads_v7_2.py (v7 and v7.1 files untouched). Kid is parametrised through env KV (json) for sweeps; defaults are the baked v7.2 values. Built-in diagnostics: DIAG/PROFILE (silhouette widths by height, ears excluded), METRIC3 (eye width/gap/outer-corner margin/mouth against the ear-less face width at eye level).
Kid: cranium widest at the temples, cheeks 0.92 x cranium, eyes rounder (x scale 1.11 vs z 1.25), mouth lifted/widened (nose-mouth / mouth-chin 0.57). Honest: measurable targets met, but the under-eye ridge (eye_clear) and the lower-face concavity in 3/4 hurt appeal; v7 (wide cheeks + blush) is about as charming. Eye ring detection is non-linear in es/esx/edx (jumps), sweep with the KV loop.
Grandpa: moustache mass (relative to measured mouth/nose-base z) merged into the beard solid mass, brows = solid mass (mean thickness 0.085 = 0.9 x eye height) + tapered locks, side tufts = crescent hugging the skull above/behind the ear. BVH hit normals can face either way: use outward() before offsetting parts.
