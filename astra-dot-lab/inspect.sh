set -eu
g++ -O3 -fopenmp foil.cpp -o /tmp/testfoil
for s in 0 1 2;do for f in 5 30 59; do /tmp/testfoil $s 1 $f 1 225 0|convert -size 225x400 -depth 8 rgb:- /tmp/q$s-$((100+f)).png;done; done
montage /tmp/q?-???.png -tile 3x -geometry +0+0 /tmp/f.jpg
