#!/bin/zsh
# usage: mont.sh out.png cols file1 file2 ...
out=$1; cols=$2; shift 2; n=$#; args=(); for f in "$@"; do args+=(-i $f); done
fl=""; ins=""; for i in {0..$((n-1))}; do fl+="[$i:v]scale=960:540[s$i];"; ins+="[s$i]"; done
lay=$(python3 -c "
c=$cols;n=$n
print('|'.join(f'{(i%c)*960}_{(i//c)*540}' for i in range(n)))")
/opt/homebrew/bin/ffmpeg -v error -y $args -filter_complex "${fl}${ins}xstack=inputs=${n}:layout=${lay}" $out
