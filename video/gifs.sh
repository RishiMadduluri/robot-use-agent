#!/bin/bash
# The two looping clips in the README, cut from the finished videos.  bash video/gifs.sh
set -e
cd "$(dirname "$0")/.."
gif() { ffmpeg -v error -y -i "$1" -an -filter_complex "[0:v]$3,scale=720:-1:flags=lanczos,tpad=stop_mode=clone:stop_duration=1.2,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" -loop 0 "$2"; }
gif media/demo_hq.mp4 media/demo.gif "select='between(t,9,19)+between(t,22,25)+between(t,27.5,30)+between(t,32.5,34)+between(t,35,39.4)',setpts=N/30/TB/1.5,fps=10"
gif media/farm.mp4 media/farm.gif "fps=10"
