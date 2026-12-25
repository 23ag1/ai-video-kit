"""Фоновая атмосфера.

Источник звука. Платных API нет, поэтому по умолчанию слои синтезируются
прямо в ffmpeg из окрашенного шума — это честно закрывает гул помещения,
вентиляцию, сетевой фон и отдалённый гомон зала. Точечные предметные звуки
(посуда, шаги, стулья) шумом не подделаешь, для них слой берёт готовый файл:

  {"file": "assets/ambience/dishes.wav", "gain": 0.35}

Куда за файлами: freesound.org с фильтром лицензии CC0, archive.org и
Wikimedia Commons. Скачанное кладётся в assets/ambience/ рядом с манифестом,
в JSON остаётся только путь и громкость. Слой с "url" скачивается один раз и
кэшируется, чтобы манифест оставался самодостаточным.
"""

from __future__ import annotations

import hashlib
import urllib.request
from pathlib import Path

from .shell import StepFailed, ffmpeg

CACHE_DIR = Path.home() / ".cache" / "still-reels" / "ambience"

SYNTH = {
    # --- нейтральные ---
    # гул помещения: низ, почти инфразвук
    "room": "anoisesrc=color=brown:amplitude=0.8,lowpass=f=220,highpass=f=35",
    # вентиляция и воздух
    "air": "anoisesrc=color=pink:amplitude=0.5,highpass=f=180,lowpass=f=1600",
    # электрический фон
    "hum": "sine=frequency=50:beep_factor=0,volume=0.35",
    # отдалённый гомон зала: розовый шум в речевой полосе с медленной качкой
    "murmur": "anoisesrc=color=pink:amplitude=0.6,highpass=f=250,lowpass=f=1100,"
              "tremolo=f=0.7:d=0.45,tremolo=f=0.13:d=0.6",

    # --- мрачные ---
    # ветер: широкий шум с медленными порывами, два несинхронных LFO
    "wind": "anoisesrc=color=brown:amplitude=1.0,highpass=f=90,lowpass=f=1400,"
            "tremolo=f=0.1:d=0.75,tremolo=f=0.31:d=0.35",
    # подвальный гул: инфразвук, давит физически
    "rumble": "anoisesrc=color=brown:amplitude=1.0,lowpass=f=75",
    # шипение плёнки
    "hiss": "anoisesrc=color=white:amplitude=0.3,highpass=f=2400",
    # виниловый треск. Простой гейт не годится: белый шум перескакивает любой
    # порог тысячи раз в секунду и получается ровное шуршание. Здесь щелчками
    # управляет отдельный медленный сигнал через sidechaingate — редкие пики
    # низкочастотного шума открывают яркий. Крест-фактор выходит около 38 дБ,
    # то есть громкие щелчки поверх тишины, как на пластинке.
    "vinyl": "anoisesrc=color=white:amplitude=1.0:seed=11[b];"
             "anoisesrc=color=brown:amplitude=1.0:seed=77,lowpass=f=90[k];"
             "[b][k]sidechaingate=threshold=0.38:ratio=9000:attack=0.02:release=5"
             ":range=0.00001,highpass=f=1100,volume=14",
    # то же, но реже и глуше — крупные щелчки и потрескивание корпуса
    "dust": "anoisesrc=color=white:amplitude=1.0:seed=23[b];"
            "anoisesrc=color=brown:amplitude=1.0:seed=91,lowpass=f=55[k];"
            "[b][k]sidechaingate=threshold=0.28:ratio=9000:attack=0.05:release=22"
            ":range=0.00001,bandpass=f=700:width_type=q:w=1.2,volume=16",

    # звон в ушах: тонкая высокая нота, от неё некомфортно
    "whine": "sine=frequency=3150:beep_factor=0,volume=0.12,vibrato=f=0.4:d=0.15",
    # пульс: субтон с сердечным ритмом
    "pulse": "sine=frequency=48:beep_factor=0,tremolo=f=1.15:d=0.95,lowpass=f=120",
    # капель в пустом помещении
    "drip": "anoisesrc=color=white:amplitude=0.5,bandpass=f=1800:width_type=q:w=8,"
            "tremolo=f=0.21:d=0.98,aecho=0.6:0.7:340|870:0.4|0.2",

    # --- музыка ---
    # тревожный дрон: открытая квинта с расстроенной терцией, медленное дыхание
    "dread": "aevalsrc=exprs=0.30*sin(2*PI*73.42*t)+0.20*sin(2*PI*110.0*t)"
             "+0.10*sin(2*PI*147.4*t)+0.07*sin(2*PI*196.0*t),"
             "vibrato=f=0.13:d=0.35,lowpass=f=1100,aecho=0.8:0.9:620|1330:0.35|0.2",
    # то же, но выше и тоньше — под финал, когда надо оставить висеть
    "dread_high": "aevalsrc=exprs=0.16*sin(2*PI*220.0*t)+0.11*sin(2*PI*293.7*t)"
                  "+0.07*sin(2*PI*311.1*t),"
                  "vibrato=f=0.1:d=0.5,lowpass=f=2600,aecho=0.8:0.9:900|1700:0.3|0.18",
}

DEFAULT_LAYERS = ({"synth": "room", "gain": 0.6}, {"synth": "air", "gain": 0.3})


def _cached_download(url: str) -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    name = hashlib.sha1(url.encode("utf-8")).hexdigest()[:16] + Path(url).suffix
    path = CACHE_DIR / name
    if path.exists():
        return path
    print(f"[amb ] качаю {url}")
    tmp = path.with_suffix(path.suffix + ".part")
    try:
        urllib.request.urlretrieve(url, tmp)
    except OSError as exc:
        raise StepFailed(f"не смог скачать слой атмосферы {url}: {exc}") from exc
    tmp.replace(path)
    return path


def _resolve_file(layer: dict, base: Path) -> Path:
    if layer.get("url"):
        return _cached_download(str(layer["url"]))
    raw = Path(str(layer["file"])).expanduser()
    path = raw if raw.is_absolute() else base / raw
    if not path.exists():
        raise StepFailed(f"слой атмосферы не найден: {path}")
    return path


def render(layers, total: float, rate: int, base: Path, out: Path,
           chain=()) -> Path | None:
    """Собирает все слои в один wav длиной ровно total секунд.

    chain — обработка всей шины атмосферы целиком: этим задаётся общее
    пространство, в котором звучат все слои сразу.
    """
    layers = list(layers) or list(DEFAULT_LAYERS)
    layers = [dict(layer) for layer in layers if float(layer.get("gain", 1.0)) > 0]
    if not layers:
        return None

    inputs: list[str] = []
    chains: list[str] = []
    labels: list[str] = []

    for i, layer in enumerate(layers):
        gain = float(layer.get("gain", 1.0))
        label = f"amb{i}"
        if layer.get("synth"):
            name = str(layer["synth"])
            if name not in SYNTH:
                raise StepFailed(f"неизвестный synth={name!r}; есть: {sorted(SYNTH)}")
            inputs += ["-f", "lavfi", "-t", f"{total:.3f}", "-i", SYNTH[name]]
            chains.append(f"[{i}:a]aresample={rate},volume={gain}[{label}]")
        elif layer.get("file") or layer.get("url"):
            path = _resolve_file(layer, base)
            inputs += ["-stream_loop", "-1", "-t", f"{total:.3f}", "-i", str(path)]
            offset = float(layer.get("start", 0.0))
            trim = f"atrim=start={offset}," if offset > 0 else ""
            chains.append(
                f"[{i}:a]{trim}aresample={rate},aformat=channel_layouts=mono,volume={gain}[{label}]"
            )
        else:
            raise StepFailed(f"слой атмосферы {layer!r}: нужен либо 'synth', либо 'file'/'url'")
        labels.append(f"[{label}]")

    space = ",".join(str(step) for step in (chain or []) if str(step).strip())
    mix = (
        f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0:duration=longest[m];"
        f"[m]{space + ',' if space else ''}"
        f"apad,atrim=0:{total:.3f},asetpts=N/SR/TB,"
        f"afade=t=in:st=0:d=0.6,afade=t=out:st={max(0.0, total - 0.8):.3f}:d=0.8[out]"
    )
    ffmpeg([
        *inputs,
        "-filter_complex", ";".join(chains) + ";" + mix,
        "-map", "[out]",
        "-ac", "1", "-ar", str(rate), "-c:a", "pcm_s16le",
        str(out),
    ], label="атмосфера")
    return out
