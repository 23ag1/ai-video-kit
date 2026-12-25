"""Локальный TTS для закадрового голоса.

Движок по умолчанию — Silero v4 (ru). Причины выбора: модель весит ~60 МБ,
качается одним файлом без гита и токенов, работает офлайн, знает русский,
ставит ударения и ё. Пакет тянет только torch, который уже стоит как
зависимость mflux, — новых тяжёлых зависимостей нет.

Про MPS: модель — это torch.package со скриптованными кусками, и на MPS она
на многих сборках torch падает. Поэтому device='auto' пробует MPS и молча
откатывается на CPU. На M-серии синтез реплики в 3–5 секунд занимает на CPU
доли секунды, так что откат ничего не стоит.
"""

from __future__ import annotations

import hashlib
import json
import urllib.request
import wave
from pathlib import Path

from . import prosody, qa
from .manifest import Episode, Shot
from .shell import StepFailed, Timings, ffmpeg

MODEL_URLS = {
    "v4_ru": "https://models.silero.ai/models/tts/ru/v4_ru.pt",
    "v3_1_ru": "https://models.silero.ai/models/tts/ru/v3_1_ru.pt",
}

SILERO_RATES = (8000, 24000, 48000)

CACHE_DIR = Path.home() / ".cache" / "still-reels" / "tts"

# замечания приёмки, не ушедшие за все попытки: по ним сборка решает,
# можно ли вообще выпускать ролик
UNRESOLVED: list[str] = []


def _model_file(name: str) -> Path:
    if name not in MODEL_URLS:
        raise StepFailed(f"неизвестная модель TTS {name!r}, есть: {sorted(MODEL_URLS)}")
    path = CACHE_DIR / f"{name}.pt"
    if path.exists():
        return path
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    print(f"[tts ] качаю модель {name} → {path}")
    tmp = path.with_suffix(".part")
    try:
        urllib.request.urlretrieve(MODEL_URLS[name], tmp)
    except OSError as exc:
        raise StepFailed(f"не смог скачать модель TTS: {exc}") from exc
    tmp.replace(path)
    return path


class SileroVoice:
    """Ленивая обёртка: модель грузится при первом реальном синтезе."""

    def __init__(self, cfg: dict) -> None:
        self.cfg = cfg
        self.rate = int(cfg["sample_rate"])
        if self.rate not in SILERO_RATES:
            raise StepFailed(f"silero умеет sample_rate из {SILERO_RATES}, а в манифесте {self.rate}")
        self._model = None
        self._device = None

    def _load(self):
        if self._model is not None:
            return self._model
        try:
            import torch
        except ImportError as exc:  # pragma: no cover
            raise StepFailed("для TTS нужен torch (он ставится вместе с mflux)") from exc

        path = _model_file(self.cfg["model"])
        model = torch.package.PackageImporter(str(path)).load_pickle("tts_models", "model")

        wanted = self.cfg.get("device", "auto")
        order = ["mps", "cpu"] if wanted == "auto" else [wanted]
        for name in order:
            if name == "mps" and not torch.backends.mps.is_available():
                continue
            try:
                model.to(torch.device(name))
                model.apply_tts(text="проверка", speaker=self.cfg["voice"], sample_rate=self.rate)
            except Exception as exc:  # noqa: BLE001 — важен факт отказа, не его тип
                print(f"[tts ] {name} не подошёл ({type(exc).__name__}), пробую дальше")
                continue
            self._device = name
            break
        else:
            raise StepFailed("ни одно устройство не завелось для TTS")

        print(f"[tts ] silero {self.cfg['model']} / {self.cfg['voice']} на {self._device}")
        self._model = model
        return model

    def speak(self, text: str, out: Path) -> None:
        """Реплика приходит читаемым русским текстом.

        В SSML её превращает pipeline/prosody.py: паузы по пунктуации, короткая
        пауза перед именем собственным внутри фразы, замедление на *выделенном*
        и ударения по словарю. Готовую разметку из манифеста тоже принимаем —
        если строка уже начинается со <speak>, она идёт как есть.
        """
        model = self._load()
        ssml = prosody.to_ssml(text, self.cfg.get("prosody"), self.cfg.get("stress"))
        kwargs = {"ssml_text": ssml}
        audio = model.apply_tts(
            speaker=self.cfg["voice"],
            sample_rate=self.rate,
            put_accent=True,
            put_yo=True,
            **kwargs,
        )
        _write_wav(out, audio.cpu().numpy(), self.rate)


def _write_wav(path: Path, samples, rate: int) -> None:
    import numpy as np

    data = np.clip(np.asarray(samples, dtype=np.float32), -1.0, 1.0)
    pcm = (data * 32767.0).astype("<i2")
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as fh:
        fh.setnchannels(1)
        fh.setsampwidth(2)
        fh.setframerate(rate)
        fh.writeframes(pcm.tobytes())


def _tighten(path: Path, cfg: dict) -> None:
    """Срезает тишину по краям и ужимает паузы внутри реплики.

    Скорость речи не трогается: диктор говорит так же, просто перестаёт
    висеть в паузах. Это и даёт плотность, о которой речь.
    """
    rules = cfg.get("tighten") or {}
    if not rules.get("enabled", True):
        return

    threshold = f"{float(rules.get('threshold_db', -45))}dB"
    keep = float(rules.get("keep_silence", 0.20))
    tmp = path.with_suffix(".tight.wav")
    ffmpeg([
        "-i", str(path),
        "-af", (
            f"silenceremove=start_periods=1:start_threshold={threshold}:start_silence=0.02"
            f":stop_periods=-1:stop_threshold={threshold}:stop_silence={keep}"
            ":detection=rms,"
            "areverse,"
            f"silenceremove=start_periods=1:start_threshold={threshold}:start_silence=0.02"
            ":detection=rms,"
            "areverse"
        ),
        "-c:a", "pcm_s16le",
        str(tmp),
    ], label="подрезка пауз")
    tmp.replace(path)


def _piece_fingerprint(text: str, cfg: dict) -> str:
    """Отпечаток одного куска.

    В него входит только то, что реально влияет на этот кусок: его текст и
    параметры синтеза. Общий отпечаток по всему cfg заставлял переозвучивать
    эпизод целиком из-за правки одного слова в словаре ударений.
    """
    payload = json.dumps([
        text, cfg.get("engine"), cfg.get("checkpoint"), cfg.get("voice"),
        cfg.get("sample_rate"), cfg.get("speed"), cfg.get("nfe_step"),
        cfg.get("accent"), cfg.get("reference"),
        # словарь ударений влияет на кусок только теми словами, что в нём есть
        {k: v for k, v in (cfg.get("stress") or {}).items()
         if k.lower() in text.lower()},
    ], ensure_ascii=False, sort_keys=True)
    return hashlib.sha1(payload.encode("utf-8")).hexdigest()[:12]


def _fingerprint(shot: Shot, cfg: dict) -> str:
    payload = json.dumps(
        [shot.vo, cfg["engine"], cfg["model"], cfg["voice"], cfg["sample_rate"],
         cfg.get("tighten"), cfg.get("prosody"), cfg.get("stress")],
        ensure_ascii=False,
    )
    return hashlib.sha1(payload.encode("utf-8")).hexdigest()[:12]


def vo_path(work: Path, shot: Shot) -> Path:
    return work / "vo" / f"vo_{shot.n:02d}.wav"


def synthesize(ep: Episode, work: Path, timings: Timings) -> dict[int, Path]:
    """Синтезирует реплики из поля vo. Возвращает {номер кадра: wav}.

    Готовые файлы переиспользуются: рядом лежит .stamp с отпечатком текста и
    голоса, если он совпал — второй раз не синтезируем.
    """
    cfg = ep.cfg["tts"]
    result: dict[int, Path] = {}
    if not cfg.get("enabled", True):
        return result

    voiced = [s for s in ep.shots if s.vo.strip()]
    if not voiced:
        return result

    engine = cfg.get("engine", "silero")
    if engine not in ("silero", "espeech"):
        raise StepFailed(f"движок TTS {engine!r} не поддержан: есть 'silero' и 'espeech'")

    if engine == "espeech":
        # у espeech кэш на уровне КУСКА, а не реплики: правка одного
        # предложения не должна переозвучивать весь эпизод
        _synthesize_espeech(ep, cfg, work, voiced, timings)
        for shot in voiced:
            result[shot.n] = vo_path(work, shot)
        return result

    pending = []
    for shot in voiced:
        out = vo_path(work, shot)
        stamp = out.with_suffix(".stamp")
        if out.exists() and stamp.exists() and stamp.read_text(encoding="utf-8") == _fingerprint(shot, cfg):
            print(f"[skip] реплика {shot.n:02d} уже озвучена")
        else:
            pending.append(shot)
        result[shot.n] = out

    if not pending:
        return result

    if False:
        pass
    else:
        voice = SileroVoice(cfg)
        for shot in pending:
            print(f"[tts ] реплика {shot.n:02d} …", flush=True)
            with timings.stage("tts"):
                voice.speak(shot.vo.strip(), vo_path(work, shot))
                _tighten(vo_path(work, shot), cfg)

    for shot in pending:
        vo_path(work, shot).with_suffix(".stamp").write_text(
            _fingerprint(shot, cfg), encoding="utf-8"
        )
    return result


def _synthesize_espeech(ep: Episode, cfg: dict, work: Path, pending: list[Shot],
                        timings: Timings) -> None:
    """ESpeech озвучивает всю пачку за один запуск: модель весит 2.5 ГБ,
    и грузить её на каждую реплику заново — минуты впустую.

    Разметка SSML тут не нужна и не поддерживается: интонацию модель берёт
    из образца голоса, а ударения ставит ruaccent. Поэтому в текст уходит
    чистая реплика без служебных знаков.
    """
    from . import tts_espeech

    parts_dir = work / "vo" / "parts"
    parts_dir.mkdir(parents=True, exist_ok=True)

    plan: dict[int, list[tuple[Path, float]]] = {}
    batch: list[tuple[str, Path]] = []
    stale: set[int] = set()
    marks: dict[Path, str] = {}
    for shot in pending:
        pieces = prosody.segments(shot.vo, cfg.get("prosody")) or [(prosody.plain(shot.vo), 0.0)]
        plan[shot.n] = []
        for i, (text, pause) in enumerate(pieces):
            piece = parts_dir / f"vo_{shot.n:02d}_{i:02d}.wav"
            plan[shot.n].append((piece, pause))
            mark = _piece_fingerprint(text, cfg)
            stamp = piece.with_suffix(".stamp")
            if (piece.exists() and stamp.exists()
                    and stamp.read_text(encoding="utf-8") == mark):
                continue
            batch.append((text, piece))
            marks[piece] = mark
            stale.add(shot.n)

    # лишние куски от прежней разбивки только мешают и путают приёмку
    keep = {p for pieces in plan.values() for p, _ in pieces}
    for old in parts_dir.glob("vo_*.wav"):
        if old not in keep:
            old.unlink(missing_ok=True)
            old.with_suffix(".stamp").unlink(missing_ok=True)

    for shot in pending:
        if not vo_path(work, shot).exists():
            stale.add(shot.n)

    if not batch:
        print(f"[skip] озвучка вся из кэша ({len(plan)} реплик)")
    ready = len(plan) - len(stale)
    if batch and ready:
        print(f"[skip] {ready} реплик(и) взяты из кэша")

    if not batch:
        for shot in pending:
            if shot.n in stale:
                _join_parts(plan[shot.n], vo_path(work, shot), int(cfg["sample_rate"]))
        return

    numbers = ", ".join(f"{n:02d}" for n in sorted(stale))
    print(f"[tts ] ESpeech: переозвучиваю {len(stale)} реплик(и) ({numbers}), "
          f"кусков {len(batch)} …", flush=True)
    with timings.stage("tts"):
        unresolved = tts_espeech.synthesize(
            cfg,
            ep.source.parent if ep.source else work,
            batch,
        )
        UNRESOLVED.extend(unresolved)
        # Края кусков подрезает сам синтез — ДО приёмки, чтобы измерялся тот же
        # звук, который уйдёт в ролик. Здесь звук больше не трогает никто:
        # любая обработка после приёмки делает её вердикт недействительным.
        # Именно на этом уже обожглись — подрезка укорачивала кусок, и темп
        # 4.6 слов/с на проверке превращался в 4.9 в готовом файле.
        warnings: list = []
        for shot in pending:
            warnings += qa.check_text(shot.n, shot.vo, cfg.get("stress") or {})
        for shot in pending:
            texts = [t for t, path in batch
                     if path.name.startswith(f"vo_{shot.n:02d}_")]
            for text, (piece, _) in zip(texts, plan[shot.n]):
                warnings += qa.check_part(shot.n, text, piece)
        qa.report(warnings)
        for piece, mark in marks.items():
            piece.with_suffix(".stamp").write_text(mark, encoding="utf-8")
        for shot in pending:
            if shot.n in stale:
                _join_parts(plan[shot.n], vo_path(work, shot), int(cfg["sample_rate"]))


def _trim_edges(path: Path, cfg: dict) -> None:
    """Снимает тишину только по краям куска. Порог мягкий: у тихих окончаний
    затухание уходит низко, и агрессивный порог срезает конец слова."""
    rules = cfg.get("tighten") or {}
    threshold = f"{float(rules.get('edge_threshold_db', -55))}dB"
    tmp = path.with_suffix(".trim.wav")
    ffmpeg([
        "-i", str(path),
        "-af", (
            f"silenceremove=start_periods=1:start_threshold={threshold}"
            ":start_silence=0.02:detection=rms,"
            "areverse,"
            f"silenceremove=start_periods=1:start_threshold={threshold}"
            ":start_silence=0.05:detection=rms,"
            "areverse"
        ),
        "-c:a", "pcm_s16le", str(tmp),
    ], label="подрезка краёв")
    tmp.replace(path)


def _join_parts(parts: list[tuple[Path, float]], out: Path, rate: int) -> None:
    """Склеивает куски реплики, вставляя между ними тишину нужной длины."""
    if len(parts) == 1 and parts[0][1] <= 0:
        ffmpeg(["-i", str(parts[0][0]), "-ar", str(rate), "-ac", "1",
                "-c:a", "pcm_s16le", str(out)], label="реплика")
        return

    inputs: list[str] = []
    chains: list[str] = []
    labels: list[str] = []
    for i, (path, pause) in enumerate(parts):
        inputs += ["-i", str(path)]
        pad = f",apad=pad_dur={pause}" if pause > 0 else ""
        chains.append(f"[{i}:a]aresample={rate},aformat=channel_layouts=mono{pad}[p{i}]")
        labels.append(f"[p{i}]")

    ffmpeg([
        *inputs,
        "-filter_complex",
        ";".join(chains) + ";" + "".join(labels) + f"concat=n={len(parts)}:v=0:a=1[out]",
        "-map", "[out]", "-ar", str(rate), "-ac", "1", "-c:a", "pcm_s16le", str(out),
    ], label="склейка реплики")
