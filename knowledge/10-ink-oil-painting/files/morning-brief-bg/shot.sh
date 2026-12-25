#!/bin/zsh
# ./shot.sh wide|tall day|night имя  -> PNG в 01_images
cd "${0:a:h}"; [[ $1 == wide ]] && S=2880,2520 || S=1440,2680
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --allow-file-access-from-files --hide-scrollbars --enable-logging=stderr --window-size=$S --user-data-dir=$(mktemp -d) --virtual-time-budget=60000 --screenshot="$PWD/../01_images/$3.png" "file://$PWD/index.html?c=$1&t=$2" 2>&1 | grep -E "CONSOLE|written" | cut -c1-260
