#!/usr/bin/env python3
"""Build the release firmware image from the stock L6 v1.10 L6.BIN. No device access.

Writes release/<version>/:
  L6.BIN        the firmware image, copied to the card root to update the L6
  SHA256SUMS    its hash (check with: shasum -a 256 -c SHA256SUMS)
  manifest.json what was built, from which sources and stock image
  recipe.json   the release as a recipe for the browser patcher (no stock
                data; tools/firmware/recipe.py)

The recipe is also written to patcher/recipes/<version>.json and made current
in patcher/recipes/index.json. A build that does not reproduce the pinned
image hash below stops with an error, so a changed toolchain or source can
never publish a different image under the same version.

Needs Reference/L6_v1.10_E/L6.BIN (see docs/setup.md).
"""
import argparse,json
from build_deployment_probe import ROOT,SOURCE,digest
from build_stereo_only import build,plan,main as build_and_report
import recipe as recipes

VERSION='1.0.0'
PINNED='ef6368ba1c396351d0c9c2c80abd6b3b30e1c96131a8949df31983b05ac17d94'

def main():
    a=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--out',default=str(ROOT/'release'),help='parent folder (default: release/)')
    args=a.parse_args()
    build_and_report()
    built=ROOT/'build/controller-pages'
    data=(built/'L6.BIN').read_bytes()
    if digest(data)!=PINNED:raise SystemExit(f'Build {digest(data)} does not match pinned release {PINNED}')
    t=plan()
    out=(ROOT/args.out)/VERSION;out.mkdir(parents=True,exist_ok=True)
    path=out/'L6.BIN'
    if path.exists() and path.read_bytes()!=data:raise SystemExit(f'Refusing to overwrite a different {path}')
    path.write_bytes(data)
    (out/'SHA256SUMS').write_text(f'{PINNED}  L6.BIN\n')
    manifest=json.loads((built/'manifest.json').read_text());manifest['version']=VERSION
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    recipe=recipes.make(SOURCE.read_bytes(),data,t['pack'],VERSION)
    if recipes.stock_bytes(SOURCE.read_bytes(),recipe):raise SystemExit('Recipe contains stock firmware bytes')
    text=json.dumps(recipe,indent=1)+'\n'
    (out/'recipe.json').write_text(text)
    shelf=ROOT/'patcher/recipes';shelf.mkdir(parents=True,exist_ok=True)
    (shelf/f'{VERSION}.json').write_text(text)
    index=shelf/'index.json'
    versions=sorted({*json.loads(index.read_text()).get('versions',[]),VERSION} if index.exists() else {VERSION},
                    key=lambda v:tuple(int(x) for x in v.split('.')))
    index.write_text(json.dumps(dict(current=VERSION,versions=versions),indent=1)+'\n')
    print(json.dumps(dict(version=VERSION,folder=str(out),l6_bin_sha256=PINNED,recipe=str(shelf/f'{VERSION}.json'))))
if __name__=='__main__':main()
