# Как отдать мне эффект

Кладёшь файл в чат (или в `importers/samples/`), я прогоняю `node importers/import_effect.mjs <файл>`.
Рабочие эффекты попадают в `library.json` и регистрируются как техники (pass / transition) через `registerAll()`.
Проверка глазами: `importers/test.html` показывает всё на `assets/cover.png` (скрины в `test_out/`).

| Откуда | Что прислать | Что происходит |
|---|---|---|
| Цветокор / LUT | `.cube` (3D, 17-65 узлов) | pass `lut:<имя>`, параметр `strength` 0..1. Парсер = three.js LUTCubeLoader. 1D-LUT не поддержан |
| ShaderToy | текст шейдера с `mainImage` (`.glsl`) | pass. `iTime`, `iResolution`, `iChannel0` = наш кадр. Нет: iChannel1-3, мультипасс, звук, мышь. Лицензия ShaderToy по умолчанию CC BY-NC-SA: присылай только то, где автор разрешил |
| ISF | `.fs` | pass, а если есть `startImage/endImage/progress` - transition. Рендерит interactive-shader-format. Буферы с обратной связью верны только при рендере кадров по порядку |
| gl-transitions.com | `.glsl` (формат `vec4 transition(vec2 uv)`) | transition `gl:<имя>`, параметры из `uniform ... // = default`. Весь каталог (149 шт, MIT) уже в пакете `gl-transitions` |
| After Effects: текст/фигуры | Lottie `.json` (плагин Bodymovin/LottieFiles -> Export) | в Remotion: `<Lottie>` из `@remotion/lottie`; в canvas-пути: pass `lottie:<имя>`. Нет: эффекты слоёв (blur, glow), экспрессии не всё, видео-слои |
| After Effects: пресет | `.ffx` | **не исполняется** (AE нет). `ae_inspect.py` читает matchName эффектов, имена и значения параметров, текст экспрессий и говорит по `ae_map.json`, какая у нас техника ("есть" / "нужна новая"). Ключевые кадры и типы значений не разбираются |
| After Effects: проект | `.aep` | список слоёв/эффектов через py-aep (`.venv/bin/aep-inspect`), не исполняется |
| Premiere | `.prfpset` | `ppro_inspect.py`: эффекты (matchName = как в AE), параметры, значения |
| DaVinci Resolve | `.drfx` / `.setting` | `resolve_inspect.py`: ноды Fusion, их параметры, код Custom/Fuse (GLSL-подобный - можно отдать как шейдер) |
| CapCut | ничего слать не надо, если проект на этом Маке | `capcut_inspect.py [папка черновика]`: список эффектов/переходов черновика + их `.frag` из кэша CapCut (`~/Movies/CapCut/User Data/Cache/effect`). Только для личного изучения, шейдеры ByteDance |
| Что угодно ещё | **видео с эффектом** | **Если эффект только на видео - пришли видео, разберу покадрово и соберу технику** (кадры + похожий шейдер/параметры подбираются на глаз, это приближение, не копия) |

## Что честно не работает
- Любой AE-эффект нельзя «запустить»: только перевести (Lottie для текста/фигур, шейдер/LUT для обработок, остальное руками по отчёту).
- `ae_map.json` составлен вручную и неполный; неизвестные matchName печатаются как unknown.
- Внутри Remotion-рендера адаптеры ещё не проверены - проверены на странице в Chrome.

## Лицензии образцов (`library/`, `samples/`)
| Файл | Лицензия |
|---|---|
| CrossWarp, GlitchMemories, GlitchDisplace `.glsl` | MIT (gl-transitions) |
| `badtv.fs` | MIT (VIDVOX, текст в файле) |
| `isf_mix.fs` | MIT (репозиторий interactive-shader-format-js) |
| `vhs.shadertoy.glsl`, `chromaglitch.shadertoy.glsl` | CC0, написаны здесь (не с shadertoy.com) |
| `xt3.cube`, `lut17.cube` | тестовые данные чужих репозиториев (Cube-LUT-Loader, CubeLutTest), лицензия не уточнена: только тест |
| `l_starfish.json` (Lottie) | тест из airbnb/lottie-web (репо MIT, автор анимации не указан): только тест |
| `random.ffx`, `speed.ffx` | The-Chacal/FFX; `sample_1.ffx` FFX-Compatibility-Tool; `.prfpset` notoow/premiere-pro-prfpset-analysis; `crt.drfx` PanosonicYouth/Resolve-Effects: только для проверки парсеров, не использовать в клипах |

Зависимости (npm): interactive-shader-format (ISC), gl-transition + gl-transitions (MIT), three (MIT), lottie-web (MIT), remotion/@remotion/lottie (см. лицензию Remotion). Python (`.venv`): py-aep (MIT).
Сборка бандла для test.html: `node build.mjs`. Тест: `python3 -m http.server 8765 --bind 127.0.0.1 --directory ~/films/musicpage`, затем `node test_run.mjs`.
