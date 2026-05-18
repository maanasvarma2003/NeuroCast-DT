"""
Digital Twin inference bridge: runs NeuroCastDT (TransLOB + Fusion + RegimeEncoder + forecaster)
on features derived from live prices, breadth, and sentiment.

Macro TFT is optional (requires a trained TimeSeriesDataSet); we inject a deterministic z_macro
tensor so the full stack executes without random macro noise.

No bundled checkpoint ships with the repo; set NEUROCAST_CKPT to a .pt file for fine-tuned weights.
"""
from __future__ import annotations

import math
import os
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

_ROOT = Path(__file__).resolve().parents[2]
import sys

if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

_TORCH = None
_MODEL = None
_CACHE_KEY: Optional[Tuple] = None
_CACHE_VAL: Optional[Dict[str, Any]] = None
_CACHE_T: float = 0.0
_CACHE_TTL = 0.28
_CKPT_TRIED = False
_CKPT_OK = False


def _torch():
    global _TORCH
    if _TORCH is None:
        import torch

        _TORCH = torch
    return _TORCH


def _weights_path() -> Optional[Path]:
    env = (os.environ.get("NEUROCAST_CKPT") or "").strip()
    if env:
        p = Path(env)
        if p.is_file():
            return p
    cand = _ROOT / "neurocast_dt" / "weights" / "neurocast_dt.pt"
    if cand.is_file():
        return cand
    return None


def _load_model():
    global _MODEL, _CKPT_TRIED, _CKPT_OK
    torch = _torch()
    if _MODEL is None:
        from neurocast_dt.models.neurocast_model import NeuroCastDT

        _MODEL = NeuroCastDT()
        _MODEL.eval()
    if not _CKPT_TRIED:
        _CKPT_TRIED = True
        wp = _weights_path()
        if wp:
            try:
                try:
                    sd = torch.load(wp, map_location="cpu", weights_only=True)
                except TypeError:
                    sd = torch.load(wp, map_location="cpu")
                if isinstance(sd, dict) and "state_dict" in sd:
                    sd = sd["state_dict"]
                _MODEL.load_state_dict(sd, strict=False)
                _CKPT_OK = True
            except Exception:
                _CKPT_OK = False
    return _MODEL


def _build_x_lob(
    sensex_price: float,
    sensex_change_pct: float,
    sentiment: float,
    advances: int,
    declines: int,
) -> "torch.Tensor":
    torch = _torch()
    ch = float(sensex_change_pct or 0)
    sent = float(max(0.0, min(1.0, sentiment)))
    breadth = (advances - declines) / 30.0 if advances + declines else 0.0
    px = max(1.0, float(sensex_price or 1.0))
    logp = math.log(px)

    lob = np.zeros((1, 100, 40), dtype=np.float32)
    for t in range(100):
        w = t / 99.0
        momentum = ch / 100.0 * (0.35 + 0.65 * w)
        cycle = math.sin(w * math.pi * 2) * 0.15 * (ch / max(0.5, abs(ch) + 0.5))
        base = momentum + cycle + (sent - 0.5) * 0.08 + breadth * 0.06
        for f in range(40):
            lob[0, t, f] = base + math.sin(f * 0.41 + t * 0.07) * 0.04 + (f % 5) * 0.002 * logp / 12.0
    return torch.from_numpy(lob)


def _build_z_macro(
    sensex_change_pct: float,
    sentiment: float,
    advances: int,
    declines: int,
    heuristic_regime: List[float],
) -> "torch.Tensor":
    torch = _torch()
    z = np.zeros((1, 128), dtype=np.float32)
    z[0, 0] = float(sensex_change_pct or 0) / 5.0
    z[0, 1] = float(sentiment - 0.5) * 2.0
    z[0, 2] = (advances - 15) / 15.0
    z[0, 3] = (declines - 15) / 15.0
    for i, p in enumerate(heuristic_regime[:4]):
        z[0, 4 + i] = float(p)
    for i in range(8, 128):
        z[0, i] = math.sin(i * 0.17 + z[0, 0]) * 0.12 + z[0, i % 4 + 4] * 0.05
    return torch.from_numpy(z)


def _normalize_probs(v: List[float]) -> List[float]:
    s = sum(max(0.01, x) for x in v)
    return [round(x / s, 4) for x in v]


def run_twin(
    *,
    sensex_price: float,
    sensex_change_pct: float,
    sentiment: float,
    advances: int,
    declines: int,
    heuristic_regime_probs: List[float],
) -> Optional[Dict[str, Any]]:
    """Single forward pass: blended regime probs + short horizon curve. Returns None if torch/model fails."""
    try:
        torch = _torch()
        model = _load_model()
    except Exception:
        return None

    key = (
        round(float(sensex_price or 0), 1),
        round(float(sensex_change_pct or 0), 2),
        int(advances),
        int(declines),
        tuple(round(x, 3) for x in (heuristic_regime_probs or [])[:4]),
    )
    global _CACHE_KEY, _CACHE_VAL, _CACHE_T
    now = time.time()
    if _CACHE_VAL is not None and key == _CACHE_KEY and (now - _CACHE_T) < _CACHE_TTL:
        return _CACHE_VAL

    hp = list(heuristic_regime_probs) if heuristic_regime_probs and len(heuristic_regime_probs) >= 4 else [0.7, 0.1, 0.05, 0.15]
    hp = _normalize_probs(hp)

    x_lob = _build_x_lob(sensex_price, sensex_change_pct, sentiment, advances, declines)
    z_m = _build_z_macro(sensex_change_pct, sentiment, advances, declines, hp)

    try:
        with torch.no_grad():
            z_twin, r_probs, r_emb, z_macro = model(x_lob, None, z_macro_override=z_m)
            mp = r_probs[0].detach().float().cpu().numpy().tolist()
            mp = _normalize_probs([float(x) for x in mp])
            blended = _normalize_probs([0.62 * hp[i] + 0.38 * mp[i] for i in range(4)])

            combined = torch.cat([z_twin, r_emb], dim=1)
            raw_ret = float(model.forecaster(combined)[0, 0].item())
            raw_ret = max(-3.0, min(3.0, raw_ret))
            neural_drift = raw_ret * 0.012
            session_drift = (sensex_change_pct / 100.0) * 0.22
            drift = 0.28 * neural_drift + 0.72 * session_drift
            bull_w, bear_w, crash_w, corr_w = blended
            bias = (bull_w - bear_w) * 0.0006 - (crash_w + corr_w) * 0.00025
            drift += bias
            drift = max(-0.006, min(0.006, drift))

            cur = float(sensex_price)
            forecast = []
            for j in range(1, 6):
                step = drift * (j / 5.0)
                p = cur * (1 + step)
                forecast.append(
                    {
                        "time": (datetime.now() + timedelta(minutes=j * 12)).isoformat(),
                        "price": round(p, 2),
                    }
                )

        out = {
            "regime_probs": blended,
            "model_regime_probs": mp,
            "heuristic_regime_probs": hp,
            "sensex_forecast": forecast,
            "checkpoint_loaded": bool(_CKPT_OK),
        }
        _CACHE_KEY = key
        _CACHE_VAL = out
        _CACHE_T = now
        return out
    except Exception:
        return None


def scale_forecast_to_stock(
    sensex_forecast: List[dict],
    sensex_price: float,
    sensex_change_pct: float,
    stock_price: float,
    stock_change_pct: float,
) -> List[dict]:
    if not sensex_forecast or stock_price <= 0:
        return []
    sx_ch = float(sensex_change_pct or 0)
    st_ch = float(stock_change_pct or 0)
    if abs(sx_ch) < 0.02:
        beta = 1.0
    else:
        beta = st_ch / sx_ch
    beta = max(0.35, min(2.2, beta))
    out = []
    base_sx = float(sensex_forecast[0].get("price") or sensex_price or 1.0)
    for pt in sensex_forecast:
        sp = float(pt.get("price") or base_sx)
        rel = (sp - base_sx) / base_sx if base_sx else 0.0
        out.append({"time": pt["time"], "price": round(float(stock_price) * (1 + rel * beta), 2)})
    return out
