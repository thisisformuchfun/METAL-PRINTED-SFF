#!/usr/bin/env bash
# Assemble docs/ (the GitHub Pages root) from rendered stills, the film, simulation figures and the web models.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PY:-/opt/venv/bin/python}
GLTFPACK=${GLTFPACK:-/opt/tools/gltf/node_modules/.bin/gltfpack}
mkdir -p docs/media docs/model docs/data docs/sim docs/readme

# stills -> JPEG
jpg() { # src dst width quality
  [ -f "$1" ] && ffmpeg -y -loglevel error -i "$1" -vf "scale=$3:-2:flags=lanczos" -q:v "${4:-3}" "$2" && echo "  $2" || echo "  (missing $1)"
}
S=build/stills
if [ -f $S/hero_wide.png ]; then jpg $S/hero_wide.png docs/media/hero.jpg 1920 2; else jpg $S/hero_front.png docs/media/hero.jpg 1920 2; fi
jpg $S/hero_front.png   docs/media/hero_front.jpg    1600
jpg $S/frame_only.png   docs/media/frame.jpg         1600
jpg $S/rear_ribs.png    docs/media/rear.jpg          1600
jpg $S/cut_gpu.png      docs/media/cut_gpu.jpg       1600
jpg $S/board.png        docs/media/board.jpg         1600
jpg $S/heart.png        docs/media/heart.jpg         1600
jpg $S/macro_skin.png   docs/media/macro_skin.jpg    1600
jpg $S/hero_right.png   docs/media/viewer_poster.jpg 1400
jpg $S/organs.png       docs/media/organs.jpg        1600
jpg $S/gpu.png          docs/media/gpu.jpg           1600
jpg $S/hero_low.png     docs/media/hero_low.jpg      1600
jpg $S/side_profile.png docs/media/side.jpg          1600
jpg $S/top_down.png     docs/media/top.jpg           1600
jpg $S/macro_ports.png  docs/media/macro_ports.jpg   1600
jpg $S/macro_knuckle.png docs/media/macro_knuckle.jpg 1600
jpg $S/macro_tube.png   docs/media/macro_tube.jpg    1600
# (the exploded views and the assembly loop are cropped and written by tools/make_readme_media.py)
# V2 (the frame as the manifold): render/shots.py v2_* and render/exploded.py --table explode_v2
jpg $S/v2_hero.png       docs/media/v2_hero.jpg       1920 2
# V3 proposal stills (build/marrow_v3_hero.blend, rendered into build/v3_stills)
for n in v3_hero v3_ghost v3_heart v3_heart_ghost v3_frame; do jpg build/v3_stills/$n.png docs/media/$n.jpg 1600; done
jpg $S/v2_hero_wide.png  docs/media/v2_hero_wide.jpg  1920 2     # the site's hero (V2 is the default build)
for n in v2_ghost v2_ghost_rear v2_rear v2_hilum v2_vertebra v2_frame organs_v2; do jpg $S/$n.png docs/media/$n.jpg 1600; done
# the exploded still is framed wide: crop it to the parts (and off the floor's edge)
[ -f $S/v2_exploded.png ] && ffmpeg -y -loglevel error -i $S/v2_exploded.png -vf "crop=1360:765:300:95" -q:v 3 docs/media/v2_exploded.jpg
# V2 viewer screenshots (tools/shoot_v2.js)
for m in glass glass-bare undock bone; do
  [ -f build/v2_shots/v2-$m.png ] && ffmpeg -y -loglevel error -i build/v2_shots/v2-$m.png -vf "scale=1600:-2:flags=lanczos" -q:v 4 docs/readme/v2-viewer-$m.jpg
done
[ -f docs/readme/v2-viewer-glass-bare.jpg ] && cp docs/readme/v2-viewer-glass-bare.jpg docs/readme/v2-viewer.jpg
# theatre screenshots for the README (tools/shoot_theatre.js)
for m in whole exploded heat flow inside; do
  [ -f build/theatre_shots/theatre-$m.png ] && ffmpeg -y -loglevel error -i build/theatre_shots/theatre-$m.png -vf "scale=1600:-2:flags=lanczos" -q:v 4 docs/readme/theatre-$m.jpg
done

# film
[ -f build/film/film.mp4 ] && cp build/film/film.mp4 docs/media/film.mp4 && cp build/film/film_poster.jpg docs/media/film_poster.jpg && echo "  film copied"
[ -f build/film/short.mp4 ] && cp build/film/short.mp4 docs/media/short.mp4 && cp build/film/short_poster.jpg docs/media/short_poster.jpg && echo "  short cut copied"

# viewer bundles (three.js included); skipped where esbuild is not installed
ESBUILD=${ESBUILD:-/opt/tools/web/node_modules/.bin/esbuild}
if [ -x "$ESBUILD" ]; then
  for v in viewer theatre v2; do
    NODE_PATH=$(dirname "$(dirname "$ESBUILD")") "$ESBUILD" docs/js/$v.src.js --bundle --minify --format=iife --target=es2019 --outfile=docs/js/$v.bundle.js --log-level=warning
  done
fi

# web models (meshopt-compressed)
if [ -f build/web_parts_raw.glb ]; then
  $GLTFPACK -i build/web_parts_raw.glb -o docs/model/marrow.glb -cc -kn -km -vp 14 >/dev/null
  $GLTFPACK -i build/web_host_raw.glb -o docs/model/marrow_host.glb -cc -kn -km -si 0.22 -vp 13 >/dev/null
  ls -la docs/model
fi
if [ -f build/web_v2_parts_raw.glb ]; then
  $GLTFPACK -i build/web_v2_parts_raw.glb -o docs/model/marrow_v2.glb -cc -kn -km -vp 14 >/dev/null
  $GLTFPACK -i build/web_v2_host_raw.glb -o docs/model/marrow_v2_host.glb -cc -kn -km -si 0.22 -vp 13 >/dev/null
fi
if [ -f build/web_cut_raw.glb ]; then $GLTFPACK -i build/web_cut_raw.glb -o docs/model/marrow_cut.glb -cc -kn -km -vp 14 >/dev/null; fi

# artifact page: the part of index.html between the PAGE markers, without the head/body wrapper
$PY - <<'PYEOF'
import pathlib, re
s = pathlib.Path('docs/index.html').read_text()
body = s[s.index('<!--PAGE-->') + len('<!--PAGE-->'):s.index('<!--/PAGE-->')]
body = re.sub(r'<!--HEADEND-->.*?<!--/HEADEND-->', '', body, flags=re.S)
# that host serves web data types only: wrap each GLB as base64 in JSON and tell the viewer
import base64, json
out = pathlib.Path('build/artifact')
(out / 'model').mkdir(parents=True, exist_ok=True)
for name in ('marrow', 'marrow_host', 'marrow_cut'):
    src = pathlib.Path('docs/model') / (name + '.glb')
    if src.exists():
        (out / 'model' / (name + '.b64.json')).write_text(json.dumps({'b64': base64.b64encode(src.read_bytes()).decode()}))
flag = '<script>window.MARROW_MODEL_B64 = true;</script>\n'
i = body.index('<script src="js/app.js">')
body = body[:i] + flag + body[i:]
(out / 'marrow.html').write_text(body.strip() + '\n')
# the theatre is a page of its own there: a whole document, with the same flag
th = pathlib.Path('docs/theatre.html').read_text().replace('<!--FLAGS-->', flag.strip())
(out / 'theatre.html').write_text(th)
print('  artifact page', len(body), 'chars')
PYEOF
du -sh docs
