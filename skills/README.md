# Скиллы автора для Claude Code (11)

Каждая папка — готовый скилл: `SKILL.md` плюс скрипты и справочные файлы. Чтобы подключить, скопируй папку в `~/.claude/skills/<имя>/` (все сразу: `cp -r skills/*/ ~/.claude/skills/`, сначала проверь, что там нет скиллов с теми же именами), перезапусти Claude Code. Скилл включается сам по описанию в `SKILL.md` или командой `/<имя>`.

| Скилл | Для чего | Что нужно поставить |
|---|---|---|
| music-visual | Клип, моушн или визуализатор под трек, покадровый рендер: intake → синхрон → мир → движок → агенты → правила вкуса → QA → мастер 1440/4K и вертикаль. Вырос из клипа web20 | Node, Playwright, ffmpeg, Python (`scripts/analyze.py`) |
| cartoon-style | Визуальные стили для мультиков кодом: Blender headless без генеративных моделей, модель стиля из 8 слоёв, бенч ~4 с на стиль, каст в четырёх жанрах | Blender 5.2, MPFB 2, numpy; модели окружения — см. ниже |
| ink-wash-painting | Китайская живопись тушью любого сюжета как живая браузерная картина (WebGL2 + Canvas), 7 шагов с проверками, `kit/`, `references/pitfalls.md`, примеры, евалы | Браузер; `kit/serve.py` для локального сервера |
| calligraphy | Любое латинское слово росчерковой каллиграфией в векторный SVG, без шрифта | Python 3; `scripts/write.sh` сам создаст `.venv` и поставит numpy, scipy, pillow |
| episode | Идея истории → манифест эпизода JSON → сборка вертикального ролика | Сам конвейер описан в `knowledge/01-vertical-episodes` |
| visual-taste | Вкус в визуальных решениях: типографика, цвет, ритм, иерархия, движение; как не выглядеть «средне» | — |
| site-teardown | Разобрать любой сайт в чертёж: приёмы, весь код анимаций, план сборки | Браузер/Playwright |
| asset-fetch | Найти и скачать 3D-модели, HDRI и текстуры для Blender через API (Sketchfab, Poly Haven, ambientCG) без браузера | Ключ Sketchfab — свой |
| frontend-quality | Стандарт качества интерфейса: рубрика на 50 пунктов и механические проверки в настоящем браузере | `npm install` в папке скилла (playwright, axe-core) |
| frontend-performance | Почему страница тормозит и чем лечить: 60 кадров в секунду при замедленном в 20 раз процессоре, замеры на сборке | Браузер/Playwright |
| signature-web | Сайты уровня Awwwards: порядок работ, один сильный приём, бюджеты производительности для тяжёлой графики; библиотека разборов сайтов | Браузер/Playwright |

## Что вырезано из копий и где взять
- **Все скиллы:** `.git`, `.venv`, `node_modules`, `__pycache__`; пути с Мака заменены на `~`. Зависимости ставятся заново (таблица выше).
- **cartoon-style:** убраны модели окружения `bench/assets/*.glb` (Rock_1, Bush_1, BirchTree_1, CommonTree_1) — это чужие низкополигональные модели Quaternius, CC0: https://quaternius.com. Список и условия — `bench/assets/CREDITS.txt`. Генератор людей MPFB 2: https://github.com/makehumancommunity/mpfb2 (или https://extensions.blender.org/add-ons/mpfb/). База Blender Studio Human Base Meshes: https://www.blender.org/download/demo/asset-bundles/human-base-meshes/
- **ink-wash-painting:** убрана анимация `docs/scene-live.gif` (2,8 МБ). Опубликованная версия скилла: https://github.com/23ag1/ink-wash-painting-skill. Образец, на котором учились: https://github.com/LingDong-/shan-shui-inf
- **signature-web:** убраны скриншоты сайтов `library/*.png` (чужие сайты, тяжёлые) и разборы рабочих сайтов автора. Текстовые разборы `library/*.md` и `*.json` остались, ссылки на картинки в них теперь битые.
- **frontend-quality:** опубликованная версия: https://github.com/23ag1/frontend-quality
- **site-teardown:** опубликованная версия: https://github.com/23ag1/site-teardown-skill
