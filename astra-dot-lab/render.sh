set -euo pipefail
g++ -O3 -fopenmp foil.cpp -o /tmp/astrafoil
for s in 0 1 2;do
 /tmp/astrafoil "$s" 1 0 60 540 0 | ffmpeg -v error -y -f rawvideo -video_size 540x960 -pixel_format rgb24 -framerate 30 -i - -c:v libx264 -threads 3 -crf 18 -pix_fmt yuv420p -movflags faststart proof/h$s.mp4
done
