"""Бэкенд генерации: HTTP API приложения Draw Things.

Draw Things поднимает у себя A1111-совместимый сервер (/sdapi/v1/txt2img) и
считает уже скачанными своими моделями — ничего докачивать не нужно.

Включается в приложении: настройки → API Server → Protocol: HTTP, порт 7860.

Оговорка про размеры: Draw Things работает с кратными 64. Поэтому кадры
генерируются в gen_width×gen_height (по умолчанию 1152×2048 — точные 9:16 и
оба кратны 64), а до 1080×1920 доводит уже монтаж.
"""

from __future__ import annotations

import base64
import json
import urllib.error
import urllib.request
from pathlib import Path

from .manifest import Episode, Shot
from .shell import StepFailed

TIMEOUT = 900


def _endpoint(cfg: dict, path: str) -> str:
    host = cfg.get("host", "127.0.0.1")
    port = int(cfg.get("port", 7860))
    return f"http://{host}:{port}{path}"


def _post(url: str, payload: dict) -> dict:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")[:500]
        raise StepFailed(f"Draw Things ответил {exc.code} на {url}\n{body}") from exc
    except urllib.error.URLError as exc:
        raise StepFailed(
            f"не достучался до Draw Things по {url}: {exc.reason}\n"
            "Включи в приложении: настройки → API Server → Protocol: HTTP, "
            "порт совпадает с backend.port в манифесте."
        ) from exc


def check(ep: Episode) -> None:
    """Ранняя проверка, чтобы не ловить отказ на середине эпизода."""
    cfg = ep.cfg["backend"]
    _post(_endpoint(cfg, "/sdapi/v1/options"), {})


def generate(ep: Episode, shot: Shot, prompt: str, out: Path) -> None:
    cfg = ep.cfg["backend"]
    width, height = ep.gen_size

    payload = {
        "prompt": prompt,
        "negative_prompt": ep.cfg.get("negative", ""),
        "width": width,
        "height": height,
        "steps": int(ep.cfg["steps"]),
        "seed": int(ep.cfg["seed"]) + shot.n,
        "cfg_scale": float(ep.cfg.get("guidance") or 1.0),
        "batch_size": 1,
        "n_iter": 1,
    }
    if cfg.get("model"):
        payload["model"] = cfg["model"]
    payload.update(cfg.get("options") or {})

    data = _post(_endpoint(cfg, "/sdapi/v1/txt2img"), payload)
    images = data.get("images") or []
    if not images:
        raise StepFailed(f"Draw Things не вернул картинку для кадра {shot.n}: {str(data)[:300]}")

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(base64.b64decode(images[0]))
