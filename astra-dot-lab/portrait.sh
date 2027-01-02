set -euo pipefail
g++ -O3 -fopenmp foil.cpp -o /tmp/astrafoil
for s in 3;do
 /tmp/astrafoil "$s" 1 0 60 1080 0 | ffmpeg -v error -y -f rawvideo -video_size 1080x1920 -pixel_format rgb24 -framerate 30 -i - -vf scale=540:960 -c:v libx264 -threads 3 -crf 18 -pix_fmt yuv420p -movflags faststart proof/h$s.mp4
done
