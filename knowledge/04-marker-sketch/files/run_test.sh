#!/bin/bash
# Тест двух Z-Image LoRA на 6 сюжетах из клипа
cd ~/ComfyUI
SUBJ=(
 "a wine bottle, two wine glasses and a candle"
 "an ashtray with a cigarette"
 "a food delivery insulated backpack bag"
 "a pair of sunglasses"
 "people sitting around a long table, top-down view"
 "plates of food on a table"
)
TAIL="single subject, isolated on plain white paper, minimal lines, no shading, no color, monochrome"
for i in "${!SUBJ[@]}"; do
  n=$((i+1))
  [ $n -gt 1 ] && .venv/bin/python run_style.py --model zimage --lora illustration/journal_sketching_zit:0.9 \
    --prompt "rfri10, quick loose black ink line drawing of ${SUBJ[$i]}, $TAIL" --size 1024x1024 --seed $n --tag ms_journal_0$n 2>&1 | tail -1
  .venv/bin/python run_style.py --model zimage --lora illustration/doodle_redmond_zit:0.9 \
    --prompt "DoodleRedm, doodle, naive black marker drawing of ${SUBJ[$i]}, $TAIL" --size 1024x1024 --seed $n --tag ms_redmond_0$n 2>&1 | tail -1
done
cp output/ms_journal_0* output/ms_redmond_0* ~/Desktop/Проекты/art/lab/marker-sketch/02_gen/
echo ALL DONE
