#!/bin/bash
# finish.sh <frames dir> <audio.wav> <out.mp4>  - bloom, vignette, fades, sound
set -e
ffmpeg -y -loglevel error -framerate 24 -i "$1/%04d.png" -i "$2" -filter_complex "[0:v]format=gbrp,split[a][b];[b]curves=all='0/0 0.62/0 1/1',gblur=sigma=16[g];[a][g]blend=all_mode=screen:all_opacity=0.55,vignette=PI/5.5,fade=in:0:10,fade=out:254:10,format=yuv420p[v]" -map "[v]" -map 1:a -c:v libx264 -crf 16 -preset slow -c:a aac -b:a 192k -movflags +faststart -shortest "$3"
