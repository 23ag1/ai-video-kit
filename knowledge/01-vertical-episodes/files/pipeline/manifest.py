"""Чтение и валидация манифеста эпизода.

Манифест — единственный источник данных о конкретной истории. Всё, чего в нём
нет, берётся из дефолтов ниже: это параметры конвейера, а не эпизода.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SHOT_TYPES = ("image", "text", "black")

DEFAULTS: dict[str, Any] = {
    "width": 1080,
    "height": 1920,
    "fps": 30,
    "steps": 4,
    "seed": 0,
    "style_suffix": "",
    # разрешение генерации; None -> width/height. Draw Things работает с
    # кратными 64, поэтому эпизод обычно ставит сюда 1152×2048 (точные 9:16)
    "gen_width": None,
    "gen_height": None,
    "model": "schnell",
    "quantize": 8,
    "backend": {
        "name": "dtcli",          # dtcli | dtscript | drawthings | mflux
        "model": None,            # имя .ckpt (dtcli) или модели в приложении
        "binary": None,           # dtcli: путь к draw-things-cli, None — искать в PATH
        "models_dir": None,       # dtcli: None — папка моделей Draw Things
        "offline": True,          # dtcli: не ходить в сеть за моделями
        "host": "127.0.0.1",      # drawthings: где слушает HTTP API
        "port": 7860,
        "options": {},            # drawthings: что угодно ещё в тело запроса txt2img
        "wait_seconds": 1800,     # dtscript: сколько ждать картинки от скрипта
    },
    "look": {
        # во сколько раз апскейлим кадр перед zoompan — чем больше, тем
        # плавнее движение и тем медленнее рендер
        "supersample": 2,
        "grain": 9,
        "saturation": 0.85,
        "contrast": 1.06,
        "zoom_max": 1.18,
        "pan_zoom": 1.15,
        "crf": 21,
        "preset": "medium",
        # аналоговый грейд: мерцание, увод цвета, смаз, дрожь кадра
        "analog": {
            "enabled": False,
            "softness": 0.0,      # gblur, размывает как дешёвая оптика
            "chroma_shift": 0,    # px, увод красного и синего в разные стороны
            "smear": 0,           # кадров в tmix, 2-3 дают аналоговый шлейф
            "flicker": 0.0,       # амплитуда мерцания яркости
            "flicker_hz": 8.5,
            "jitter": 0,          # px, вертикальная дрожь кадра
            "vignette": 0.0,      # 0 — выключено, 1 — сильное затемнение краёв
            "black_level": 0.0,   # подъём чёрного, как на переписанной кассете
        },
    },
    "text_style": {
        "fontfile": None,          # None -> первый найденный из FONT_CANDIDATES
        "fontsize": 86,
        "fontcolor": "white",
        "line_spacing": 22,
        "background": "black",
    },
    "tts": {
        "enabled": True,
        "engine": "silero",       # silero | espeech
        # ESpeech: клонирование голоса, интонация приезжает с образца
        "checkpoint": "podcaster",   # sft | sft95k | podcaster | rl1 | rl2
        "reference": {"audio": None, "text": None},
        "python": None,           # путь к .venv-tts/bin/python, None — искать рядом
        "speed": 1.0,
        "nfe_step": 32,
        "duration_margin": 1.25,  # запас длительности, чтобы модель успевала договорить
        "accent": True,           # ударения через ruaccent
        "language": "ru",
        "model": "v4_ru",
        "voice": "eugene",
        "sample_rate": 48000,
        "device": "auto",          # auto | cpu | mps
        "lead": 0.25,              # тишина перед репликой внутри кадра
        "tail": 0.45,              # тишина после реплики внутри кадра
        # правила превращения текста в SSML, см. pipeline/prosody.py
        "prosody": {
            "breaks": {},          # переопределение пауз по знакам препинания
            "paragraph": 700,
            "pause_short": 240,    # знак | в тексте реплики
            "pause_long": 560,     # знак ||
            "pause_hiatus": 110,   # стык «гласная + и/а/о» — иначе слова слипаются
            "accent_pitch": "high",   # что делает _слово_ внутри фразы
            "accent_final_pitch": "low",  # оно же в конце предложения
            "accent_rate": None,
            "emphasis_rate": "slow",  # что делает *фраза*
            "emphasis_pitch": None,
        },
        # ударения ставим ТОЛЬКО там, где silero ошибается: омографы, редкие
        # формы, имена. Помечать всё подряд вредно — неверная пометка звучит
        # хуже, чем догадка модели.
        "stress": {
            "голоса": "голос+а",       # мн. ч., не г+олоса
            "девяносто": "девян+осто",
            "заперта": "заперт+а",
            "домотана": "дом+отана",
            "изнутри": "изнутр+и",
            "вплотную": "вплотн+ую",
        },
        # подрезка пауз: silero дышит между фразами, и на монтаже это провисает
        "tighten": {
            "enabled": True,
            "threshold_db": -45,   # что считать тишиной
            "keep_silence": 0.20,  # до скольки секунд ужимать паузу внутри реплики
        },
    },
    "audio": {
        "voice_gain": 1.0,
        "ambience_gain": 0.22,
        "duck": True,              # приглушать атмосферу под голосом
        # приведение мастера к громкости, которую ждут соцсети.
        # None — не трогать; иначе loudnorm с этими целями (LUFS, true peak, LRA)
        "loudness": {"i": -14, "tp": -1.5, "lra": 11},
        "layers": [],              # см. pipeline/ambience.py
        # обработка всей шины атмосферы: общее пространство для всех слоёв сразу
        "ambience_chain": [],
        # обработка голоса перед сведением: тело, разборчивость, плотность.
        # Список фильтров ffmpeg — переопределяется целиком из манифеста.
        "voice_chain": [
            "highpass=f=85",
            "equalizer=f=180:t=q:w=1.0:g=1.5",
            "equalizer=f=2700:t=q:w=1.4:g=3",
            "acompressor=threshold=0.06:ratio=4:attack=8:release=160:makeup=2",
            "deesser=i=0.35",
        ],
    },
}

FONT_CANDIDATES = (
    "/System/Library/Fonts/Supplemental/Georgia.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    "/Library/Fonts/Arial.ttf",
)


class ManifestError(ValueError):
    pass


def _merge(base: dict, override: dict | None) -> dict:
    """Рекурсивное слияние без мутации исходников."""
    out = dict(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


@dataclass(frozen=True)
class Shot:
    n: int
    type: str
    dur: float
    prompt: str = ""
    text: str = ""
    vo: str = ""
    move: str = "in"
    raw: dict = field(default_factory=dict, repr=False)


@dataclass(frozen=True)
class Episode:
    id: str
    title: str
    shots: tuple[Shot, ...]
    cfg: dict
    source: Path | None = None

    @property
    def width(self) -> int:
        return int(self.cfg["width"])

    @property
    def height(self) -> int:
        return int(self.cfg["height"])

    @property
    def fps(self) -> int:
        return int(self.cfg["fps"])

    @property
    def gen_size(self) -> tuple[int, int]:
        """Разрешение, в котором генерятся картинки (до монтажа)."""
        return (
            int(self.cfg["gen_width"] or self.cfg["width"]),
            int(self.cfg["gen_height"] or self.cfg["height"]),
        )


def _validate_shot(item: Any, index: int) -> Shot:
    if not isinstance(item, dict):
        raise ManifestError(f"shots[{index}] должен быть объектом")

    for key in ("n", "dur", "type"):
        if key not in item:
            raise ManifestError(f"shots[{index}]: нет обязательного поля {key!r}")

    kind = item["type"]
    if kind not in SHOT_TYPES:
        raise ManifestError(f"кадр {item['n']}: неизвестный type={kind!r}, ожидался один из {SHOT_TYPES}")

    dur = float(item["dur"])
    if dur <= 0:
        raise ManifestError(f"кадр {item['n']}: dur должен быть > 0")

    if kind == "image" and not str(item.get("prompt", "")).strip():
        raise ManifestError(f"кадр {item['n']}: type=image без prompt")
    if kind == "text" and not str(item.get("text", "")).strip():
        raise ManifestError(f"кадр {item['n']}: type=text без text")

    return Shot(
        n=int(item["n"]),
        type=kind,
        dur=dur,
        prompt=str(item.get("prompt", "")),
        text=str(item.get("text", "")),
        vo=str(item.get("vo", "") or ""),
        move=str(item.get("move", "in")),
        raw=item,
    )


def _shared_stress(base: Path) -> dict[str, str]:
    """Общий словарь ударений на весь сериал. Найденная ошибка правится один
    раз и действует во всех эпизодах — иначе каждый новый текст наступает на
    те же грабли."""
    for candidate in (base / "assets" / "stress.json", base.parent / "assets" / "stress.json"):
        if candidate.exists():
            data = json.loads(candidate.read_text(encoding="utf-8"))
            return {k: v for k, v in data.items() if not k.startswith("_")}
    return {}


def load(path: Path) -> Episode:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ManifestError(f"манифест не найден: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ManifestError(f"битый JSON в {path}: {exc}") from exc

    if not isinstance(data, dict):
        raise ManifestError("манифест должен быть JSON-объектом")
    if not str(data.get("id", "")).strip():
        raise ManifestError("в манифесте нет поля 'id' — по нему называются work/ и итоговый mp4")

    shots_raw = data.get("shots")
    if not isinstance(shots_raw, list) or not shots_raw:
        raise ManifestError("в манифесте нет непустого списка 'shots'")

    shots = tuple(_validate_shot(item, i) for i, item in enumerate(shots_raw))

    numbers = [s.n for s in shots]
    if len(set(numbers)) != len(numbers):
        raise ManifestError(f"номера кадров 'n' повторяются: {sorted(numbers)}")

    cfg = _merge(DEFAULTS, {k: v for k, v in data.items() if k not in ("id", "title", "shots")})
    # порядок важен: общий словарь -> дефолты -> то, что задал сам эпизод
    cfg["tts"]["stress"] = {
        **_shared_stress(path.resolve().parent),
        **(cfg["tts"].get("stress") or {}),
    }
    return Episode(
        id=str(data["id"]),
        title=str(data.get("title", data["id"])),
        shots=shots,
        cfg=cfg,
        source=path.resolve(),
    )


def resolve_font(cfg: dict) -> str:
    explicit = cfg["text_style"].get("fontfile")
    if explicit:
        if not Path(explicit).exists():
            raise ManifestError(f"шрифт не найден: {explicit}")
        return explicit
    for candidate in FONT_CANDIDATES:
        if Path(candidate).exists():
            return candidate
    raise ManifestError(
        "не нашёл ни одного системного шрифта с кириллицей — "
        "укажи text_style.fontfile в манифесте"
    )
