"""Strategie in test: logica pura (nessun ordine vero, nessun database).
Candela = [tempo, apertura, chiusura, massimo, minimo, volume]; tutte le candele passate sono GIA' CHIUSE."""
from __future__ import annotations

from typing import Any, Optional

import desk_logic as DK

COST = 0.003          # costi di andata e ritorno (commissioni + scarto di prezzo), come nei test fatti sul passato
POC_LOOKBACK = 180    # candele a 4 ore usate per trovare il POC (circa un mese)
POC_WAIT = 12         # candele (48 ore) entro cui deve arrivare il ritest dopo la rottura
POC_TOL_ATR = 0.25    # il prezzo deve toccare la zona del POC (POC piu' o meno 0,25 ATR)
STOP_ATR = 0.3        # lo stop sta 0,3 ATR oltre il POC (o oltre l'ombra del ritest)
STOP_MAX_ATR = 3.0    # se lo stop sarebbe piu' lontano di 3 ATR non entro


def _avg_vol(c: list[list[float]], end: int, n: int = 20) -> float:
    w = c[max(0, end - n):end]
    return sum(x[5] for x in w) / len(w) if w else 0.0


def poc_retest(c4: list[list[float]], vol_mult: float = 1.2) -> tuple[Optional[dict[str, Any]], str]:
    """Rottura e ritest del POC. Ritorna (segnale o None, frase che dice a che punto siamo).
    1) POC calcolato sulle candele PRIMA della rottura; 2) una candela a 4 ore CHIUDE (col corpo) oltre il POC, con volume alto;
    3) il prezzo non rientra; 4) l'ultima candela chiusa torna a toccare la zona del POC e richiude nella direzione della rottura."""
    n = len(c4)
    if n < 80:
        return None, "pochi dati"
    a = DK.atr(c4[-60:], 14)
    if not a or a <= 0:
        return None, "pochi dati"
    j = n - 1
    last_state = "nessuna rottura del POC nelle ultime 48 ore: aspetto"
    for i in range(j - 1, max(j - POC_WAIT, 21) - 1, -1):
        vp = DK.vprofile(c4[:i], lookback=POC_LOOKBACK)
        if not vp:
            continue
        poc = vp[0]
        for side in ("long", "short"):
            up = side == "long"
            brk = c4[i][2] > poc and c4[i - 1][2] <= poc if up else c4[i][2] < poc and c4[i - 1][2] >= poc
            if not brk:
                continue
            avg = _avg_vol(c4, i)
            vr = c4[i][5] / avg if avg > 0 else 0.0
            if vr < vol_mult:
                last_state = "rottura del POC %.6g senza volume (%.1f volte la media): la ignoro" % (poc, vr)
                continue
            mid = c4[i + 1:j]
            if any((x[2] <= poc) if up else (x[2] >= poc) for x in mid):
                last_state = "il prezzo e' rientrato dopo la rottura del POC %.6g: rottura falsa, aspetto" % poc
                continue
            far = max(x[3] for x in c4[i:j]) if up else min(x[4] for x in c4[i:j])
            if (far - poc if up else poc - far) < 0.5 * a:
                last_state = "rottura del POC %.6g ma il prezzo non si e' allontanato abbastanza: aspetto" % poc
                continue
            k = c4[j]
            touched = (k[4] <= poc + POC_TOL_ATR * a) if up else (k[3] >= poc - POC_TOL_ATR * a)
            closed_ok = (k[2] > poc and k[2] > k[1]) if up else (k[2] < poc and k[2] < k[1])
            if not touched:
                last_state = "%s: rotto il POC %.6g, aspetto che il prezzo torni a toccarlo (ritest)" % ("RIALZO" if up else "RIBASSO", poc)
                continue
            if not closed_ok:
                last_state = "ritest del POC %.6g toccato ma la candela non chiude nella direzione giusta: aspetto" % poc
                continue
            entry = k[2]
            stop = min(k[4], poc) - STOP_ATR * a if up else max(k[3], poc) + STOP_ATR * a
            dist = abs(entry - stop)
            if dist <= 0 or dist > STOP_MAX_ATR * a:
                last_state = "ritest valido ma lo stop sarebbe troppo lontano (oltre %g ATR): non entro" % STOP_MAX_ATR
                continue
            return ({"side": side, "poc": poc, "entry": entry, "stop": stop, "atr": a, "vol_ratio": vr, "break_ago": j - i},
                    "SEGNALE: %s dopo rottura e ritest del POC %.6g" % (side, poc))
    return None, last_state


def make_target(side: str, entry: float, stop: float, target_r: float, move: Optional[float], min_r: float) -> tuple[Optional[float], Optional[str], float]:
    """Obiettivo = target_r volte il rischio, ma non oltre il movimento tipico reale (se noto). Ritorna (obiettivo, motivo se scartato, R reale)."""
    dist = abs(entry - stop)
    d = target_r * dist
    if move and move > 0:
        d = min(d, move * entry)
    r = d / dist if dist > 0 else 0.0
    if r < min_r:
        return None, "obiettivo realistico a %.2f volte il rischio, sotto il minimo %.2f: non entro" % (r, min_r), r
    return (entry + d if side == "long" else entry - d), None, r


def size(equity: float, risk_pct: float, entry: float, stop: float) -> tuple[float, float]:
    """(importo in USDC, perdita massima in USDC). Niente leva: l'importo non supera il capitale."""
    risk_usdc = equity * risk_pct / 100.0
    dist = abs(entry - stop) / entry
    notional = min(equity, risk_usdc / (dist + COST))
    return notional, notional * (dist + COST)


def pnl(side: str, entry: float, exit_: float, notional: float) -> float:
    g = (exit_ - entry) / entry if side == "long" else (entry - exit_) / entry
    return notional * (g - COST)


def exit_check(side: str, price: float, stop: float, target: float, last_close_1h: Optional[float], entry: float) -> Optional[str]:
    """Obiettivo: basta toccarlo. Stop: conta la CHIUSURA a 1 ora oltre il livello (le ombre no); emergenza se il prezzo va oltre 1,5 volte la distanza dello stop."""
    up = side == "long"
    if (price >= target) if up else (price <= target):
        return "obiettivo"
    if last_close_1h is not None and ((last_close_1h <= stop) if up else (last_close_1h >= stop)):
        return "stop"
    emergency = stop - 0.5 * abs(entry - stop) if up else stop + 0.5 * abs(entry - stop)
    if (price <= emergency) if up else (price >= emergency):
        return "emergenza"
    return None
