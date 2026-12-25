#!/bin/bash
# Датасет для своей LoRA: каждый сюжет через Journal Sketching (ZIT) и Sketchy Sharpie (SDXL)
#   ./run_dataset.sh journal|sharpie|both
cd ~/ComfyUI || exit 1
MODE=${1:-journal}  # Sharpie отклонён владельцем 13.11
OUT=~/Desktop/Проекты/art/lab/marker-sketch/02_gen/dataset
mkdir -p "$OUT"
SUBJ=(
 "a coffee cup on a saucer" "a desk lamp" "an old telephone" "a pair of sneakers" "a bicycle"
 "a cat sitting" "a sleeping dog" "a potted plant" "a wooden chair" "a guitar"
 "a vintage car" "a city bus" "a microphone on a stand" "a pair of headphones" "a smartphone"
 "a laptop on a table" "a stack of books" "an open notebook with a pen" "a burger and fries" "a bowl of noodles with chopsticks"
 "a slice of pizza" "a croissant" "a bunch of bananas" "a fish on a plate" "a bottle of beer"
 "a cocktail glass with a lemon" "a kettle" "a frying pan with eggs" "a refrigerator" "a bathtub"
 "a bed with pillows" "an armchair" "a window with curtains" "a door with a key" "a staircase"
 "a street lamp" "a fire hydrant" "a traffic light" "a shopping cart" "a camera"
 "a wristwatch" "a gold chain necklace" "a baseball cap" "a hoodie on a hanger" "a backpack"
 "a suitcase" "an umbrella" "a bouquet of flowers" "a tree" "a palm tree"
 "a mountain with a cloud" "a small house" "a car steering wheel" "a gas station pump" "a cash register"
 "a stack of banknotes" "a playing card" "a pair of dice" "a skull" "a hand making a peace sign"
 "a hand holding a cigarette" "a face in profile" "a man sitting on a chair" "a woman walking" "two people talking"
 "a crowd of people" "a bird on a branch" "a horse" "a snail" "a cactus"
)
TAIL="single subject, isolated on plain white paper, simple, few lines, minimal details, no shading, no color, monochrome"
for i in "${!SUBJ[@]}"; do
  n=$(printf %02d $((i+1)))
  if [ "$MODE" != sharpie ] && [ ! -f "$OUT/journal_$n.png" ]; then
    .venv/bin/python run_style.py --model zimage --lora illustration/journal_sketching_zit:0.9 \
      --prompt "rfri10, quick loose black ink line drawing of ${SUBJ[$i]}, $TAIL" \
      --size 1024x1024 --seed $((100+i)) --tag ds_journal_$n 2>&1 | tail -1
    cp "$(ls -t output/ds_journal_${n}_* | head -1)" "$OUT/journal_$n.png"
  fi
  if [ "$MODE" != journal ] && [ ! -f "$OUT/sharpie_$n.png" ]; then
    .venv/bin/python run_style.py --model sdxl --lora illustration/sketchy_sharpie_sdxl:1.0 \
      --prompt "black and white drawing, sharpie marker doodle of ${SUBJ[$i]}, simple naive sketch, white paper background, monochrome" \
      --negative "color, shading, gradient, anime, realistic, photo, text, watermark, signature" \
      --size 1024x1024 --seed $((100+i)) --tag ds_sharpie_$n 2>&1 | tail -1
    cp "$(ls -t output/ds_sharpie_${n}_* | head -1)" "$OUT/sharpie_$n.png"
  fi
done
echo ALL DONE
