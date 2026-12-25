# Мокапы устройств в Blender

Всё работает headless — Blender открывать не нужно.

```bash
B=/Applications/Blender.app/Contents/MacOS/Blender
```

## 0. Тестовые паттерны

```bash
$B --background --python tools/make_test_pattern.py -- --out input
```

Кладёт в `input/` три PNG в нативном разрешении экранов. Углы разноцветные,
в центре треугольник вверх — если UV зеркальная или повёрнутая, это видно сразу.

## 1. Скачать модель

Sketchfab → **Download** → **glTF (.glb)**, положить в `models/`.
Проверить лицензию: NC и editorial для коммерческого сайта не годятся.

## 2. Осмотреть модель

```bash
$B --background --python blender/inspect_model.py -- --model models/mbp14.glb --device mbp14
```

Печатает все меши с размерами и оценкой «похоже на экран». Отсюда берутся
имена для `--screen` и `--lid`.

## 3. Плоский мокап

```bash
$B --background --python blender/build.py -- \
  --device iphone17pm --model models/iphone.glb \
  --screenshot input/testpattern_iphone17pm.png \
  --out out/iphone_flat.png --long-side 2400 --samples 256 --mask
```

Выдаёт:
- `out/iphone_flat.png` — рендер с прозрачным фоном и контактной тенью
- `out/iphone_flat.screen.json` — координаты экрана в пикселях рендера
- `out/iphone_flat_mask.png` — зелёная маска для проверки

Проверить координаты:

```bash
$B --background --python tools/verify_rect.py -- out/iphone_flat.png
```

Расхождение до ~1 px — норма (антиалиасинг). Больше — выбран не тот меш экрана.

## 4. Герой под углом

```bash
$B --background --python blender/build.py -- \
  --device ipadpro13 --model models/ipad.glb \
  --out out/ipad_hero.png --mode hero --yaw 22 --pitch 12 --samples 512
```

Если в логе `WARNING: device extends past the frame` — поднять `--margin`.

## 5. Оверлей живого контента

```bash
python3 tools/make_overlay.py out/iphone_flat.screen.json --out out/overlay.html
```

Ортографический рендер → чистый CSS в процентах, без JS.
Перспективный → `matrix3d` плюс ~15 строк JS для ресайза (bbox на наклонном
экране перекосит контент, поэтому прямоугольник там не годится).

## 6. Анимация крышки MacBook

```bash
$B --background --python blender/animate_lid.py -- \
  --model models/mbp14.glb --screen Screen --lid Lid,Screen,Glass \
  --screenshot input/testpattern_mbp14.png \
  --out out/lid --frames 72 --hold 12 --samples 256
```

`--lid` можно не указывать, если крышка в модели — отдельная ветка иерархии;
скрипт попробует определить сам и честно откажется, если не сможет.

Контент экрана **запекается в рендер**: живой оверлей на движущемся экране
рассинхронизируется. Для бегущих цифр — PNG-последовательность:

```bash
  --sequence input/dash_0001.png --sequence-length 72
```

## 7. Кодирование

```bash
tools/encode.sh out/lid 30 '#fafafa'
```

- `out/lid.mp4` — H.264 поверх плоского фона. **Это то, что идёт на сайт.**
- `out/lid.webm` — VP9 с альфой. Safari его не проигрывает вообще.
- `out/lid/poster.png` — последний кадр под `<video poster>` и под живой оверлей.

Папку с кадрами перед повторным рендером надо чистить — старые кадры другого
размера ломают кодирование (скрипт это ловит и говорит явно).

## Полезные флаги

| Флаг | Зачем |
|---|---|
| `--screen NAME` | детектор ошибся — указать меш экрана вручную |
| `--emission 1.3` | экран тусклый |
| `--view-transform Standard` | нужны точные цвета экрана (AgX их приглушает) |
| `--margin 1.3` | устройство упирается в край кадра |
| `--hdri path.hdr` | своя HDRI вместо процедурного студийного света |
| `--no-shadow` | без контактной тени |
| `--save-blend out/x.blend` | сохранить сцену и доработать руками |
| `--no-render` | собрать сцену и координаты без рендера (быстро) |

## Три ракурса: витрина, крышка, поворот

```bash
B=/Applications/Blender.app/Contents/MacOS/Blender
M="--model-mbp14 models/mbp14.glb --model-iphone17pm models/iphone17.glb --model-ipadpro13 models/ipad13.glb"
```

**Витрина, три устройства, 2400×1500**

```bash
$B --background --python blender/showcase.py -- $M \
  --shot-mbp14 input/dash.png --shot-ipadpro13 input/tablet.png --shot-iphone17pm input/phone.png \
  --resolution 2400 1500 --samples 512 --out out/demo_showcase.png
```

Раскладка задаётся флагами `--pos-<device> X Y` и `--yaw-<device>`, ракурс —
`--azimuth` / `--elevation`. Если в лог упало `WARNING: a body is cut off` —
поднять `--margin`.

**Открытие крышки MacBook, 72 кадра, 2000×1300**

```bash
$B --background --python blender/animate_lid.py -- \
  --model models/mbp14.glb --screen <имя> --lid <имена> \
  --resolution 2000 1300 --frames 72 --hold 0 \
  --start-angle 20 --rest-angle 105 --power-on-deg 35 55 \
  --sequence input/dash_0001.png --sequence-length 72 \
  --samples 256 --out out/demo_lid
```

**Поворот телефона, 90 кадров, 1200×1600**

```bash
$B --background --python blender/orbit_phone.py -- \
  --model models/iphone17.glb --screen <имя> \
  --resolution 1200 1600 --frames 90 --yaw-range -10 10 \
  --screenshot input/phone.png --samples 256 --out out/demo_phone
```

Петля бесшовная: последний ключ поворота стоит на кадре 90, а рендерятся 0..89,
поэтому крайняя поза не повторяется дважды.
