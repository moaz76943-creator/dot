set -eu
mkdir -p proof
for f in ../inputb/*{master,014,018}.mp4 ../inputa/*master*.mp4;do
 ffmpeg -v error -y -i "$f" -vf "select='eq(n,0)+eq(n,15)+eq(n,30)+eq(n,60)',scale=144:256,tile=4x1" -frames:v 1 "proof/$(basename "$f").png"
done
