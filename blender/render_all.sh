#!/bin/zsh
# Renders every shot in order; finished frames are skipped, so it can be stopped and restarted.
cd "$(dirname "$0")/.."
for s in s04_wrong s11_final s03_knock s07_topple s10_yellow s02_stack s05_rewind s08_rewind s09_centre s06_again s01_intro; do
  mkdir -p renders/frames/$s; /Applications/Blender.app/Contents/MacOS/Blender -b -P blender/studio.py -- blender/hero.npz renders/shots/$s.json renders/frames/$s/f 2>&1 | grep -E "Error" ; echo "$(date +%H:%M:%S) $s $(ls renders/frames/$s | wc -l)"
done
