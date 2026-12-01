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
(cd media/score && $PY score.py)
PYTHONPATH=. $PY media/film/simviz.py
$PY media/film/make_film.py
$PY media/film/make_film.py --short

# 4. Web model + site
$BLENDER -b build/marrow_web.blend --python render/export_web.py
tools/build_site.sh
# 5. README: charts, banner and animations, then the text. The theatre screenshots need a browser:
#    (cd docs && python3 -m http.server 8770) & node tools/shoot_theatre.js http://localhost:8770/theatre.html build/theatre_shots
$PY tools/make_readme_charts.py
$PY tools/make_readme_media.py
$PY tools/make_readme.py
