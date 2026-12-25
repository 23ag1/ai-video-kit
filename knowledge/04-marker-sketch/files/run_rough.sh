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
  .venv/bin/python run_style.py --model zimage --lora illustration/journal_sketching_zit:0.7 \
    --prompt "rfri10, clumsy shaky felt-tip pen doodle of ${SUBJ[$i]}, wobbly uneven lines, crooked perspective, lopsided shapes, dark scribbled fills, drawn fast by a non-artist, imprecise naive sketch, small drawing in the middle of plain white paper, no color" \
    --size 1024x1024 --seed $n --tag ms_rough_0$n 2>&1 | tail -1
  cp "$(ls -t output/ms_rough_0${n}_* | head -1)" ~/Desktop/Проекты/art/lab/marker-sketch/02_gen/
done
echo ALL DONE
