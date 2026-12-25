# musicpage — автоматические lyric/motion-ролики для музыкального TikTok-паблика

Цель: трек (+обложка) → вертикальный ролик 1080×1920 без фото артиста; смесь приёмов, а не один шаблон. Модель стиля:
@viksum7772 (строчка по слову на чёрном → ночная зернистая съёмка) + brat-ударные слова во весь кадр. Разбор: ~/research_notes/tiktok/.

## Стек (готовое, своё — только связка)
- remotion/ — Remotion 4.0.540 из remotion-dev/template-tiktok; @remotion/captions, @remotion/transitions, @gl-transitions/remotion + gl-transitions 2.2.0,
  pixi.js 8.22 + pixi-filters 6.1.5 (грейд, зерно, CRT/VHS, RGB, глитч, zoom blur), fx/ (копия madk1d FX: engrave/riso/xerox).
- engine/director.mjs — свой: биты/энергия (madk1d music/sync.json) + слова → recipes/*.json; не повторяет приём подряд, сильное только на сильных ударах.
- engine/registry.js — метаданные техник (tech/*.js: теги, энергия); рендер живёт в remotion/src.
- importers/ — перевод чужих эффектов: .cube LUT, gl-transitions, ISF/ShaderToy, Lottie (@remotion/lottie); инспекторы AE .ffx, Premiere .prfpset,
  Resolve .drfx, CapCut drafts; ae_map.json; `node importers/import_effect.mjs <file>` → library.json. Инструкция: importers/README.md.
- Слова: faster-whisper large-v3 (~/comfyui/.venv), тайминги дрейфуют 0.4–1 с — сверять с якорями.

## Запуск
- Рендер рецепта: `cd remotion && npx remotion render src/index.ts Demo ../render/demo_v1.mp4 --gl=angle`
- Галерея приёма: `node tools/gallery_recipe.mjs <kind>/<name>` → рендер с --props.
- Тест импортеров: importers/test_run.mjs (сервер только `--bind 127.0.0.1`, остановить после).

## Dev Notes
- External: Remotion (remotion.dev, бесплатно для частных лиц/≤3 чел.), gl-transitions (MIT), pixi-filters (MIT), three LUTCubeLoader,
  interactive-shader-format, lottie-web; faster-whisper; Depth Anything (madk1d tools/depth.py). Ресурсы и лицензии: .planning/resources.md.
- After Effects не установлен: AE-эффекты только переводятся, не исполняются. ShaderToy по умолчанию CC BY-NC-SA — в комплект не класть.
- CapCut 5.6 drafts — открытый JSON; кэш эффектов ~/Movies/CapCut/User Data/Cache/effect/ — ассеты ByteDance, только для изучения.
- Известные слабости v1: фон — стиллы (читается как слайдшоу), пережжённое свечение, шрифт по умолчанию, белый клин у inkWipe.
- rm запрещён; доставка на ~/Desktop/musicpage/.
- Brat (remotion/src/BratLyrics.tsx, id `Brat`): аналог bratify.app — слова Whisper → фразы (по пунктуации/maxWords) → карточка на слово,
  Arial Narrow (системный), строки по ширине, blur 4, точки-квадраты в паузах; фразы = строки текста (пунктуация/заглавная/пауза).
  Эталон: youtube.com/shorts/5jNcstnp9Pw (~/research_notes/tiktok/refs/yt_5jNc). props: preset white(деф.)|green|black|pink|pumpkin, mode build|word, lower, invertOnHit.
  `npx remotion render src/index.ts Brat ../render/brat.mp4 --props='{"preset":"black","mode":"word"}'`. Готового на GitHub нет (ближайший
  SHxBHAM/brat-lyrics-generator — без лицензии, тайминг через RunPod), поэтому своё ~100 строк.
- Тайминги слов: tools/align.py — lyrics.txt (строка файла = строка на экране) + трек → demucs htdemucs (вокал) → stable-ts 2.19.1
  forced alignment (faster-whisper large-v3) → [{w,t0,t1,line}]. Зависимости в .pydeps (pip --target, не трогает ComfyUI venv):
  `PYTHONPATH=.pydeps ~/comfyui/.venv/bin/python tools/align.py <track> lyrics/x.txt lyrics/x.json --start S --end E`.
  Проверено на kripipasty 19.4–28 с: совпадает с Whisper по миксу ±0.1 с; старые тайминги (hand_v2_words.json) раньше голоса на ~0.65 с.
  Начало хука (14–19 с) Whisper не слышит вообще — там выравнивание ненадёжно, нужен точный текст строки.
