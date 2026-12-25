#!/bin/bash
cd "$(dirname "$0")/.."
STYLES="${*:-photo_day photo_night_flash photo_film photo_editorial photo_flash_amateur photo_clean anime_tv anime_25d anime_retro anime_ghibli anime_dark toon_disney toon_pixar toon_flat toon_comic toon_saturday toon_anime_shot game_cg game_concept game_arcane game_samurai game_sheet ill_ink ill_pencil}"
for s in $STYLES; do
  echo "=== $s $(date +%H:%M:%S)"
  .venv/bin/python run_style.py --style "$s" --seed 42 --tag "bank/${s}_v1" 2>&1 | tail -2
done
echo ALL_DONE
