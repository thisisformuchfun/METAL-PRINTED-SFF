#!/usr/bin/env bash
# Regenerate MARROW from source. Needs the Python packages in requirements.txt, Blender 4.5 and ffmpeg.
# Override the interpreter and tools with PY=..., BLENDER=..., GLTFPACK=... if they are not under /opt.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PY:-/opt/venv/bin/python}
BLENDER=${BLENDER:-/opt/tools/blender/blender}

# 1. CAD: parameters -> nine printed parts (print STL, render meshes, metadata)
$PY -m design.params
for p in gpu_block monoblock heart m2_sink; do $PY -m design.$p 0.25; done
$PY -m design.frame 0.5
PYTHONPATH=. $PY tools/export_3mf.py
PYTHONPATH=. $PY tools/check_interference.py
$PY -m design.cutaway

# 2. Simulations
$PY -m sim.validation.validate_cell
$PY -m sim.cell.unit_cell
for m in AlSi10Mg 316L; do $PY -m sim.macro.macro_cht gpu_block $m 3.0; done
for q in 1.5 4.5; do $PY -m sim.macro.macro_cht gpu_block AlSi10Mg $q; $PY -m sim.macro.macro_cht monoblock AlSi10Mg $q; done
for m in AlSi10Mg 316L; do $PY -m sim.macro.macro_cht monoblock $m 3.0; done
$PY -m sim.fea.frame_fea 1.5
$PY -m sim.loop.loop_model
$PY -m sim.macro.passive_sink        # after the monoblock runs and the loop model: it reads both
$BLENDER -b --python render/dump_loop_paths.py    # tube centre-lines for the theatre (build/loop_paths.json)
$PY -m sim.post.site_assets
PYTHONPATH=. $PY tools/build_cut_model.py           # the 4090 block cut open, for the theatre

# 2b. V2: the frame as the manifold (organs with hilums, the two-segment wet frame), then its simulations
for p in gpu_block monoblock heart; do $PY -m design.$p 0.25 --v2; done
$PY -m design.frame2 0.5
PYTHONPATH=. $PY tools/export_3mf.py gpu_block_v2 monoblock_v2 heart_v2 frame2_lower frame2_upper
PYTHONPATH=. $PY tools/check_interference.py --v2
$PY -m sim.v2.hydraulics            # plumbing pressure drop, V1 and V2 worked out the same way
$PY -m sim.v2.loop_v2               # loop temperatures with that plumbing
$PY -m sim.v2.frame2_fea 1.5        # frame FEA, AlSi10Mg and 316L
$PY -m sim.v2.cost
$PY -m sim.v2.site_data             # build/v2_paths.json for Blender, docs/data/v2.json for the site
$PY -m sim.v2.frame2_fea 1.25 AlSi10Mg   # V2 again at 1.25 mm voxels, to compare with V3's thinner bones like for like

# 2c. V3: fused heart, lean bones (same generators with --v3; nothing in the default build or the shop changes)
for p in gpu_block monoblock; do $PY -m design.$p 0.25 --v3; done
$PY -m design.frame2 0.5 --v3
PYTHONPATH=. $PY tools/export_3mf.py gpu_block_v3 monoblock_v3 frame3_lower frame3_upper
$PY -m design.v2check --v3
PYTHONPATH=. $PY tools/check_interference.py --v3
$PY -m sim.v2.hydraulics --v3       # -> sim/out/v3/hydraulics.json
$PY -m sim.v2.loop_v2 --v3          # -> sim/out/v3/loop.json
$PY -m sim.v2.frame2_fea 1.25 AlSi10Mg --v3
$PY -m sim.v3.cost
$PY -m sim.v3.compare               # V2 vs V3 table, sim/out/v3/compare.json
$PY -m sim.v3.site_data             # docs/data/v3.json for the site

# 3. Scene, stills, film (long: path tracing on CPU)
$BLENDER -b --python render/build_blend.py -- hero
$BLENDER -b --python render/build_blend.py -- web
$BLENDER -b build/marrow_hero.blend --python render/shots.py -- still hero_front hero_low hero_right rear_ribs board gpu heart \
    macro_skin macro_knuckle macro_tube frame_only --res 1600x900 --spp 64 --exposure 0.25
$BLENDER -b build/marrow_hero.blend --python render/shots.py -- still hero_wide --res 1920x1080 --spp 64 --exposure 0.25
$BLENDER -b --python render/still_parts.py -- organs
$BLENDER -b --python render/still_parts.py -- cutaway
$BLENDER -b build/marrow_hero.blend --python render/shots.py -- still side_profile top_down macro_ports --res 1600x900 --spp 64 --exposure 0.25
$BLENDER -b build/marrow_hero.blend --python render/exploded.py -- still exploded_front --res 1920x1080 --spp 64 --az -58 --el 20 --dist 2350 --tz 250
$BLENDER -b build/marrow_hero.blend --python render/exploded.py -- still exploded_top --res 1600x900 --spp 64 --az -38 --el 46 --dist 2500 --tz 230
$BLENDER -b build/marrow_hero.blend --python render/exploded.py -- anim asm --frames 0:47 --total 48 --res 1280x720 --spp 40 \
    --az -58 --el 20 --dist 2350 --tz 250 --out build/assembly
$BLENDER -b build/marrow_hero.blend --python render/shots.py -- orbit orbit --frames 0:59 --total 60 --res 1280x720 --spp 48 \
    --exposure 0.25 --az0 -38 --az1 -17 --side 190 --out build/orbit
# V2 stills (V2 is the default build: its wide hero is the site hero and the README banner)
$BLENDER -b --python render/build_blend.py -- hero v2
$BLENDER -b --python render/build_blend.py -- web v2
$BLENDER -b build/marrow_v2_hero.blend --python render/shots.py -- still v2_hero_wide v2_hero --res 1920x1080 --spp 64 --exposure 0.25
$BLENDER -b build/marrow_v2_hero.blend --python render/shots.py -- still v2_frame v2_ghost v2_hilum v2_rear v2_vertebra v2_ghost_rear \
    --res 1600x900 --spp 64 --exposure 0.25
$BLENDER -b build/marrow_v2_hero.blend --python render/exploded.py -- still v2_exploded --table explode_v2 --res 1920x1080 --spp 64 \
    --tz 270 --dist 2900 --tx -60 --el 14
$BLENDER -b --python render/still_parts.py -- organs_v2
# V3 proposal stills
$BLENDER -b --python render/build_blend.py -- hero v3
$BLENDER -b build/marrow_v3_hero.blend --python render/shots.py -- still v3_hero v3_ghost v3_heart v3_heart_ghost v3_frame \
    --res 1600x900 --spp 64 --exposure 0.25 --out build/v3_stills
(cd media/score && $PY score.py)
PYTHONPATH=. $PY media/film/simviz.py
$PY media/film/make_film.py
$PY media/film/make_film.py --short

# 4. Web model + site
$BLENDER -b build/marrow_web.blend --python render/export_web.py
$BLENDER -b build/marrow_v2_web.blend --python render/export_web.py
tools/build_site.sh
# 5. README: charts, banner and animations, then the text. The theatre screenshots need a browser:
#    (cd docs && python3 -m http.server 8770) & node tools/shoot_theatre.js http://localhost:8770/theatre.html build/theatre_shots
#    node tools/shoot_v2.js http://localhost:8770/v2.html build/v2_shots
$PY tools/make_readme_charts.py
$PY tools/make_v2_charts.py
$PY tools/make_readme_media.py
$PY tools/make_shop.py              # Shopify drafts and prices (shop/), from the V2 cost model
$PY tools/make_readme.py
