#!/bin/zsh
cd ~/films/showcase
W=${1:-1920}; H=${2:-1080}; D=${3:-render4/16x9}; mkdir -p $D
for i in 0 1 2 3; do
  a=$(python3 -c "print($i*21.5)"); b=$(python3 -c "print(min(85.33,($i+1)*21.5))")
  node frames2.mjs $D $a $b 60 $W $H 1 0.93 > $D/../log3_${W}x${H}_$i.txt 2>&1 &
done
wait
echo finished3
