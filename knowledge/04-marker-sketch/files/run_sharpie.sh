#!/bin/bash
# Sketchy Sharpie (SDXL) на локальном novaAnimeXL, те же 6 сюжетов
cd ~/ComfyUI
SUBJ=(
 "a wine bottle, two wine glasses and a candle"
 "an ashtray with a cigarette"
 "a food delivery insulated backpack bag"
 "a pair of sunglasses"
 "people sitting around a long table, top-down view"
 "plates of food on a table"
)
for i in "${!SUBJ[@]}"; do n=$((i+1))
  .venv/bin/python run_style.py --model sdxl --lora illustration/sketchy_sharpie_sdxl:1.0 \
    --prompt "black and white drawing, sharpie marker doodle of ${SUBJ[$i]}, simple naive sketch, white paper background, monochrome" \
    --negative "color, shading, gradient, anime, realistic, photo, text, watermark, signature" \
    --size 1024x1024 --seed $n --tag ms_sharpie_0$n 2>&1 | tail -1
done
cp output/ms_sharpie_0* ~/Desktop/Проекты/art/lab/marker-sketch/02_gen/
echo ALL DONE
