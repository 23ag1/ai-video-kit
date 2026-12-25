#!/bin/bash
# Тест «менее чёткого» Journal: корявые линии, кривая перспектива, зачирканные заливки
cd ~/ComfyUI
SUBJ=(
 "a wine bottle, two wine glasses and a candle"
 "an ashtray with a cigarette"
 "a food delivery insulated backpack bag"
 "a pair of sunglasses"
 "people sitting around a long table, top-down view"
 "plates of food on a table"
)
for i in "${!SUBJ[@]}"; do
  n=$((i+1))
  .venv/bin/python run_style.py --model zimage --lora illustration/journal_sketching_zit:0.6 \
    --prompt "rfri10, unfinished rough sketch of ${SUBJ[$i]}, only a few broken strokes, open unclosed shapes, parts of the object missing, lines stop halfway, a quick gestural hint not a complete drawing, some parts smudged into dark scribbles, black graphite on white paper, black and white only, lots of empty space" \
    --size 1024x1024 --seed $n --tag ms_unfin_0$n 2>&1 | tail -1
  cp "$(ls -t output/ms_unfin_0${n}_* | head -1)" ~/Desktop/Проекты/art/lab/marker-sketch/02_gen/
done
echo ALL DONE
