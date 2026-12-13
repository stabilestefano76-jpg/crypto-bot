"""Sezione "Analisi e rischio": regole di calcolo (funzioni pure, nessun accesso a rete o database).
Candele nel formato del bot: [tempo, apertura, chiusura, massimo, minimo, volume], la piu' recente per ultima."""
from typing import Any, Optional

MAX_LEVERAGE = 10
MAINT_PCT = 0.5          # margine di mantenimento (%) usato per stimare la liquidazione
DEFAULTS: dict[str, Any] = {
    "symbols": ["BTCUSDC", "ETHUSDC", "XRPUSDC", "SOLUSDC"],
    "capital": 100.0,        # capitale della simulazione (USDC)
    "risk_pct": 1.0,         # quanto rischi per operazione, in % del capitale
    "max_leverage": 3.0,     # leva massima che il bot ti suggerisce
    "funding_day_pct": 0.03, # costo di tenere aperta una posizione con leva/short, % al giorno (stima)
    "max_open": 3,
    "vol_confirm": False,        # apre solo con volume alto (ultima candela a 4 ore >= 1,2 x media)
    "poc_target": False,         # obiettivo = POC del volume (ultimi ~30 giorni)
    "term_limit": True,          # Terminale: scarta i segnali con obiettivo oltre il movimento tipico reale
    "term_hours": 48.0,          # su quante ore si misura il movimento tipico
    "fvg_reject": False,       # conferma del rifiuto sul FVG: dopo il tocco del 50% aspetta la candela di conferma a 1 ora
    "fvg_main": False,         # FVG principale invece del piu' vicino
    "target_zone": False,      # obiettivo sulla prossima zona opposta
    "limit_entry": False,        # entrata paziente: ordine in attesa sul 50% del FVG invece di entrare subito
    "fvg_hold": False,           # tiene aperta l'operazione se il ritracciamento chiude prima del 50% del FVG
    "stop_struct": False,        # stop oltre la struttura (ultimo massimo/minimo di 30 ore) invece del limite di 2,5 ATR
    "pend_hours": 12.0,          # durata degli ordini in attesa (ore)
    "stop_max_atr": 4.0,         # con lo stop strutturale: distanza massima dello stop, in ATR
    "max_same_dir": 3,           # massimo di posizioni aperte nella STESSA direzione (long o short)
    # --- apertura automatica e gestione del rischio totale ---
    "auto_enabled": False,       # il bot apre da solo quando tutto e' d'accordo
    "auto_leverage": 1.0,        # leva massima usata dal bot (abbassata da sola se la liquidazione e' troppo vicina)
    "auto_risk_pct": 1.0,        # rischio per operazione del bot (% del capitale)
    "max_total_risk_pct": 3.0,   # somma delle perdite possibili di tutte le posizioni aperte (% del capitale)
    "daily_loss_pct": 3.0,       # se oggi hai perso questa % del capitale, nessuna nuova apertura
    "max_trades_day": 4,         # aperture automatiche al giorno
    "cooldown_min": 120,         # attesa su una moneta dopo una chiusura
    "lots": 2,                   # la posizione e' divisa in questi lotti (1-3)
    "tp1_r": 1.0,                # il primo lotto si chiude quando il guadagno vale questo multiplo del rischio
    "be_after_tp1": True,        # dopo il primo lotto lo stop va a pareggio
    "rank_on": False,            # classifica delle occasioni: con pochi posti liberi apre prima le migliori
    "streak_pause": 3,           # dopo N perdite di fila il bot si ferma per qualche ora
    "streak_pause_h": 6,
    # --- pre-analisi: il bot scandaglia tutte le coppie USDC di Bybit e sceglie le migliori ---
    "scan_enabled": False,
    "scan_top": 10,              # quante coppie tenere (1-12)
    "scan_pool": 40,             # quante coppie (le piu' scambiate) vengono analizzate a fondo (10-80)
    "scan_min_volume": 100000.0, # volume minimo nelle ultime 24 ore (USDC) per essere considerata
    "scan_every_min": 60,        # ogni quanto rifa' la scansione (minuti)
}
CFG_LIMITS = {"pend_hours": (4.0, 96.0), "risk_pct": (0.1, 6.0), "max_leverage": (1.0, float(MAX_LEVERAGE)), "funding_day_pct": (0.0, 1.0), "max_open": (1, 6), "term_hours": (12.0, 168.0), "stop_max_atr": (2.5, 8.0), "max_same_dir": (1, 6),
              "auto_leverage": (1.0, float(MAX_LEVERAGE)), "auto_risk_pct": (0.1, 6.0), "max_total_risk_pct": (0.5, 15.0),
              "daily_loss_pct": (0.5, 15.0), "max_trades_day": (1, 20), "cooldown_min": (0, 1440), "lots": (1, 3),
              "tp1_r": (0.3, 3.0), "streak_pause": (1, 10), "streak_pause_h": (1, 48),
              "scan_top": (1, 12), "scan_pool": (10, 80), "scan_min_volume": (1000.0, 1e9), "scan_every_min": (15, 1440)}
INT_KEYS = ("max_open", "max_same_dir", "max_trades_day", "cooldown_min", "lots", "streak_pause", "streak_pause_h", "scan_top", "scan_pool", "scan_every_min")
TF_WEIGHT = {"1d": 2.0, "4h": 1.5, "1h": 1.0}


def ema(values: list[float], n: int) -> Optional[float]:
    if len(values) < n or n < 1:
        return None
    k = 2.0 / (n + 1)
    e = sum(values[:n]) / n
    for v in values[n:]:
        e = v * k + e * (1 - k)
    return e


def rsi(closes: list[float], n: int = 14) -> Optional[float]:
    if len(closes) < n + 1:
        return None
    gains = losses = 0.0
    for i in range(1, n + 1):
        d = closes[i] - closes[i - 1]
        gains += max(d, 0.0); losses += max(-d, 0.0)
    ag, al = gains / n, losses / n
    for i in range(n + 1, len(closes)):
        d = closes[i] - closes[i - 1]
        ag = (ag * (n - 1) + max(d, 0.0)) / n
        al = (al * (n - 1) + max(-d, 0.0)) / n
    return 100.0 if al == 0 else 100.0 - 100.0 / (1 + ag / al)


def atr(candles: list[list[float]], n: int = 14) -> Optional[float]:
    if len(candles) < n + 1:
        return None
    trs = []
    for i in range(1, len(candles)):
        h, l, pc = candles[i][3], candles[i][4], candles[i - 1][2]
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    a = sum(trs[:n]) / n
    for t in trs[n:]:
        a = (a * (n - 1) + t) / n
    return a


def frame(candles: list[list[float]]) -> dict[str, Any]:
    """Lettura di un timeframe: tendenza, RSI, volatilita'."""
    closes = [c[2] for c in candles]
    if len(closes) < 60:
        return {"ok": False}
    price = closes[-1]
    e20, e50 = ema(closes, 20), ema(closes, 50)
    e200 = ema(closes, 200)
    a = atr(candles)
    up = price > e50 and e20 > e50 and (e200 is None or e50 > e200 * 0.995)
    down = price < e50 and e20 < e50 and (e200 is None or e50 < e200 * 1.005)
    return {"ok": True, "price": price, "trend": 1 if up else -1 if down else 0,
            "rsi": rsi(closes), "atr_pct": (a / price * 100) if a else None,
            "ema50_dist_pct": (price / e50 - 1) * 100, "has200": e200 is not None}


def analyze_market(frames: dict[str, list[list[float]]]) -> dict[str, Any]:
    """Prima cosa che fa il bot: legge 1d / 4h / 1h e dice se conviene long, short o aspettare."""
    per: dict[str, Any] = {}
    score = tot = 0.0
    for tf, w in TF_WEIGHT.items():
        f = frame(frames.get(tf) or [])
        per[tf] = f
        if f["ok"]:
            score += f["trend"] * w; tot += w
    if tot == 0:
        return {"ok": False, "reason": "dati insufficienti"}
    s = score / tot
    notes: list[str] = []
    bias = "long" if s >= 0.5 else "short" if s <= -0.5 else "attendi"
    names = {1: "al rialzo", -1: "al ribasso", 0: "incerta"}
    for tf in ("1d", "4h", "1h"):
        f = per[tf]
        if f["ok"]:
            notes.append("%s: tendenza %s, RSI %s" % (tf, names[f["trend"]], "-" if f["rsi"] is None else "%.0f" % f["rsi"]))
    h1 = per["1h"]
    volatile = bool(h1["ok"] and h1["atr_pct"] and h1["atr_pct"] > 2.5)
    if volatile:
        notes.append("Mercato molto mosso (1h): stop piu' larghi, meglio leva bassa")
    if bias == "long" and h1["ok"] and h1["rsi"] and h1["rsi"] > 75:
        notes.append("RSI 1h molto alto: il rialzo e' tirato, rischio di ritracciamento")
    if bias == "short" and h1["ok"] and h1["rsi"] and h1["rsi"] < 25:
        notes.append("RSI 1h molto basso: il ribasso e' tirato, rischio di rimbalzo")
    if bias == "attendi":
        notes.append("Le tendenze non sono d'accordo: di solito conviene aspettare")
    return {"ok": True, "bias": bias, "score": round(s, 2), "frames": per, "volatile": volatile, "notes": notes}


def liquidation_price(side: str, entry: float, lev: float) -> Optional[float]:
    if lev <= 1.0 and side == "long":
        return None  # senza leva un long non si liquida
    m = MAINT_PCT / 100.0
    if side == "long":
        return entry * (1 - 1 / lev + m)
    return entry * (1 + 1 / lev - m)


def risk_plan(side: str, price: float, candles_1h: list[list[float]], atr_val: float, *, capital: float, risk_pct: float,
              leverage: float, fee_pct: float, funding_day_pct: float, max_leverage: float,
              max_loss_usdc: Optional[float] = None, hold_days: float = 2.0, target_atr: float = 4.0,
              max_stop_atr: float = 2.5, lookback: int = 20) -> dict[str, Any]:
    """Stop, obiettivo, importo, margine, liquidazione e leva consigliata."""
    lows = [c[4] for c in candles_1h[-lookback:]]
    highs = [c[3] for c in candles_1h[-lookback:]]
    # stop = ultimo minimo/massimo delle ultime candele, ma sempre tra 1,5 ATR e 'max_stop_atr' ATR dal prezzo
    # (di base 2,5: ne' troppo stretto, ne' cosi' lontano da rendere il rischio/rendimento inutile).
    # Con lo stop strutturale il limite sale (di base 4 ATR): l'obiettivo si allontana per tenere almeno 1,6 volte il rischio.
    wide = max_stop_atr > 2.5
    if side == "long":
        d = price - (min(lows) - 0.2 * atr_val)
        d = max(1.5 * atr_val, min(d, max_stop_atr * atr_val))
        tdist = max(target_atr * atr_val, 1.6 * d if wide else 0.0)
        stop, target = price - d, price + tdist
    else:
        d = (max(highs) + 0.2 * atr_val) - price
        d = max(1.5 * atr_val, min(d, max_stop_atr * atr_val))
        tdist = max(target_atr * atr_val, 1.6 * d if wide else 0.0)
        stop, target = price + d, price - tdist
    risk_dist = abs(price - stop) / price          # frazione
    gain_dist = abs(target - price) / price
    lev = max(1.0, min(float(leverage), float(MAX_LEVERAGE)))
    # costi di andata+ritorno e di tenere la posizione
    carry = (funding_day_pct * hold_days) if (lev > 1.0 or side == "short") else 0.0
    cost_pct = 2 * fee_pct + carry
    risk_usdc = capital * risk_pct / 100.0
    if max_loss_usdc:
        risk_usdc = min(risk_usdc, max_loss_usdc)
    notional = risk_usdc / (risk_dist + cost_pct / 100.0)
    margin = notional / lev
    capped = False
    if margin > capital * 0.5:                      # mai oltre meta' del capitale come margine su una sola operazione
        margin = capital * 0.5; notional = margin * lev; capped = True
    liq = liquidation_price(side, price, lev)
    liq_dist = None if liq is None else abs(price - liq) / price
    # leva consigliata: la liquidazione deve essere almeno 1.5 volte piu' lontana dello stop
    safe = 1.0
    for L in range(1, int(min(max_leverage, MAX_LEVERAGE)) + 1):
        ld = None if liquidation_price(side, price, float(L)) is None else abs(price - liquidation_price(side, price, float(L))) / price
        if ld is None or ld >= 1.5 * risk_dist:
            safe = float(L)
    real_loss = notional * (risk_dist + cost_pct / 100.0)
    real_gain = notional * (gain_dist - cost_pct / 100.0)
    warns: list[str] = []
    if liq_dist is not None and liq_dist < 1.5 * risk_dist:
        warns.append("Con leva %gx la liquidazione e' troppo vicina allo stop: puoi perdere tutto il margine. Leva consigliata: %gx" % (lev, safe))
    if capped:
        warns.append("Importo ridotto: il margine non puo' superare meta' del capitale")
    if side == "short":
        warns.append("Short: se il prezzo sale la perdita puo' essere grande, lo stop e' obbligatorio")
    return {"side": side, "entry": price, "stop": stop, "target": target, "risk_pct_price": risk_dist * 100,
            "gain_pct_price": gain_dist * 100, "rr": gain_dist / risk_dist if risk_dist else None,
            "leverage": lev, "safe_leverage": safe, "notional": notional, "margin": margin,
            "liquidation": liq, "liq_dist_pct": None if liq_dist is None else liq_dist * 100,
            "max_loss": real_loss, "expected_gain": real_gain, "cost_pct": cost_pct, "warnings": warns}


def mirror_for_check(plan: dict[str, Any]) -> tuple[float, float]:
    """(stop, obiettivo) in forma 'long' per riusare i controlli prima di entrare anche per gli short."""
    p = plan["entry"]
    return p * (1 - plan["risk_pct_price"] / 100.0), p * (1 + plan["gain_pct_price"] / 100.0)


def pnl(side: str, entry: float, exit_: float, qty: float, fee_pct: float, funding_usdc: float, margin: float) -> float:
    gross = (exit_ - entry) * qty if side == "long" else (entry - exit_) * qty
    fees = (entry * qty + exit_ * qty) * fee_pct / 100.0
    return max(-margin, gross - fees - funding_usdc)


def typical_move(side: str, candles: list[list[float]], hours: int, last: int = 300) -> Optional[float]:
    """Movimento tipico REALE (mediana) nella direzione dell'operazione entro 'hours' ore, come frazione del prezzo."""
    cs = candles[:-1][-last:]
    h = max(1, int(hours))
    if len(cs) < h + 20:
        return None
    vals = []
    for i in range(0, len(cs) - h):
        c0 = cs[i][2]
        if c0 <= 0:
            continue
        w = cs[i + 1:i + 1 + h]
        vals.append(((c0 - min(x[4] for x in w)) if side == "short" else (max(x[3] for x in w) - c0)) / c0)
    if not vals:
        return None
    vals.sort()
    return vals[len(vals) // 2]


def vol_ok(candles_4h: list[list[float]], mult: float = 1.2, n: int = 20) -> tuple[bool, float]:
    """Volume dell'ultima candela chiusa a 4 ore rispetto alla media delle n precedenti. Candela = [t, apertura, chiusura, massimo, minimo, volume]."""
    if len(candles_4h) < n + 2:
        return True, 0.0
    avg = sum(c[5] for c in candles_4h[-n - 1:-1]) / n
    if avg <= 0:
        return True, 0.0
    r = candles_4h[-1][5] / avg
    return r >= mult, r


def vprofile(candles_4h: list[list[float]], lookback: int = 180, bins: int = 40) -> Optional[tuple[float, float, float]]:
    """Profilo del volume: (POC, bordo basso, bordo alto dell'area di valore col 70% del volume).
    Il volume di ogni candela e' distribuito in modo uniforme tra il suo minimo e il suo massimo."""
    w = candles_4h[-lookback:]
    if len(w) < 40:
        return None
    lo, hi = min(x[4] for x in w), max(x[3] for x in w)
    if hi <= lo:
        return None
    step = (hi - lo) / bins
    vol = [0.0] * bins
    for x in w:
        a, b = int((x[4] - lo) / step), min(bins - 1, int((x[3] - lo) / step))
        share = x[5] / (b - a + 1)
        for k in range(a, b + 1):
            vol[k] += share
    ip = max(range(bins), key=lambda k: vol[k])
    tot, acc, a, b = sum(vol), vol[ip], ip, ip
    while acc < 0.7 * tot and (a > 0 or b < bins - 1):
        up = vol[b + 1] if b < bins - 1 else -1
        dn = vol[a - 1] if a > 0 else -1
        if up >= dn:
            b += 1; acc += vol[b]
        else:
            a -= 1; acc += vol[a]
    return lo + (ip + 0.5) * step, lo + a * step, lo + (b + 1) * step


def fvg_ref(side: str, candles: list[list[float]], price: float, lookback: int = 40) -> Optional[dict[str, float]]:
    """FVG di riferimento sul grafico a 1 ora (solo candele chiuse; candela = [t, ?, chiusura, massimo, minimo]).
    Short: ultimo buco ribassista (minimo di k-2 sopra massimo di k) che sta sopra il prezzo, con il 50% ancora sopra.
    Long: ultimo buco rialzista sotto il prezzo, con il 50% ancora sotto. None se non c'e'."""
    cs = candles[:-1][-(lookback + 2):]
    for k in range(len(cs) - 1, 1, -1):
        if side == "short":
            lo, hi = cs[k][3], cs[k - 2][4]
            if hi > lo:
                mid = (lo + hi) / 2.0
                if mid > price:
                    return {"lo": lo, "hi": hi, "mid": mid}
        else:
            lo, hi = cs[k - 2][3], cs[k][4]
            if hi > lo:
                mid = (lo + hi) / 2.0
                if mid < price:
                    return {"lo": lo, "hi": hi, "mid": mid}
    return None


def fvg_hold(side: str, mid: float, last_close: float, cur: float, stop: float, fill: float, emergency_r: float = 2.5) -> bool:  # fvg_corpo
    """True = lo stop e' stato toccato ma e' solo un ritracciamento: tieni aperto. Conta la CHIUSURA dell'ultima candela a 1 ora."""
    d = abs(stop - fill)
    if side == "short":
        if cur >= fill + emergency_r * d:
            return False
        return last_close <= mid
    if cur <= fill - emergency_r * d:
        return False
    return last_close >= mid


def exit_hit(side: str, cur: float, stop: float, target: float, liq: Optional[float]) -> Optional[str]:
    if side == "long":
        if liq is not None and cur <= liq: return "liquidazione"
        if cur <= stop: return "stop"
        if cur >= target: return "obiettivo"
    else:
        if liq is not None and cur >= liq: return "liquidazione"
        if cur >= stop: return "stop"
        if cur <= target: return "obiettivo"
    return None


def lots_for(notional: float, wanted: int, min_lot_usdc: float = 5.5) -> int:
    """Quanti lotti si possono davvero fare: ogni lotto deve valere almeno il minimo d'ordine."""
    return max(1, min(int(wanted), int(notional // min_lot_usdc)))


def tp1_price(side: str, fill: float, stop: float, r: float) -> float:
    d = abs(fill - stop) * r
    return fill + d if side == "long" else fill - d


def tp1_hit(side: str, cur: float, tp1: float) -> bool:
    return cur >= tp1 if side == "long" else cur <= tp1


def risk_gate(*, capital: float, open_risks: list[float], new_risk: float, max_total_risk_pct: float,
              today_pnl: float, daily_loss_pct: float) -> list[str]:
    """Limiti sul rischio TOTALE (valgono per aperture automatiche e manuali)."""
    out = []
    tot = sum(open_risks) + new_risk
    if tot > capital * max_total_risk_pct / 100.0 + 1e-9:
        out.append("rischio totale %.2f USDC sopra il limite %.2f (%g%% del capitale)" % (tot, capital * max_total_risk_pct / 100.0, max_total_risk_pct))
    if today_pnl <= -capital * daily_loss_pct / 100.0:
        out.append("perdita di oggi %.2f USDC: limite giornaliero raggiunto" % today_pnl)
    return out


def streak_block(recent_pnls_newest_first: list[float], since_last_close_h: Optional[float], n: int, hours: float) -> Optional[str]:
    return None  # regola tolta su richiesta: nessuna pausa dopo le perdite di fila
    if n <= 0 or len(recent_pnls_newest_first) < n or since_last_close_h is None:
        return None
    if all(x < 0 for x in recent_pnls_newest_first[:n]) and since_last_close_h < hours:
        return "%d perdite di fila: pausa di %g ore (ne restano %.1f)" % (n, hours, hours - since_last_close_h)
    return None


STABLE_BASES = {"USDT", "USDC", "DAI", "TUSD", "FDUSD", "USDE", "PYUSD", "USDD", "USDP", "EUR", "EURI", "EURS", "AEUR", "BUSD", "USD1", "RLUSD"}
LEVERAGED_SUFFIX = ("3L", "3S", "2L", "2S", "5L", "5S", "UP", "DOWN")


def scan_candidates(tickers: list[dict], min_volume: float, pool: int) -> list[dict]:
    """Prima scrematura sull'intero elenco Bybit: solo coppie USDC vere, non stabili, non a leva, con volume sufficiente."""
    out = []
    for t in tickers:
        sym = str(t.get("symbol") or "")
        if not sym.endswith("USDC") or len(sym) <= 4:
            continue
        base = sym[:-4]
        if base in STABLE_BASES or any(base.endswith(x) and len(base) > len(x) + 1 for x in LEVERAGED_SUFFIX):
            continue
        try:
            vol = float(t.get("volValue") or 0.0)
            last = float(t.get("last") or 0.0)
        except (TypeError, ValueError):
            continue
        if vol < min_volume or last <= 0:
            continue
        try:
            ch = float(t.get("changeRate") or 0.0) * 100.0
        except (TypeError, ValueError):
            ch = 0.0
        out.append({"symbol": sym, "volume": vol, "price": last, "change24h": ch})
    out.sort(key=lambda r: r["volume"], reverse=True)
    return out[: max(1, int(pool))]


def rank_scan(rows: list[dict], top: int) -> list[dict]:
    """rows: candidati analizzati (bias, score, checks_ok, volume). Tendenza chiara + controlli passati + liquidita'."""
    n = max(1, len(rows))
    by_vol = sorted(rows, key=lambda r: r["volume"], reverse=True)
    for i, r in enumerate(by_vol):
        r["liq_bonus"] = 0.5 * (1.0 - i / n)
    for r in rows:
        r["quality"] = round(abs(r["score"]) * 2.0 + (1.0 if r["checks_ok"] else 0.0) + r["liq_bonus"], 3)
    good = [r for r in rows if r["bias"] in ("long", "short")]
    good.sort(key=lambda r: r["quality"], reverse=True)
    return good[: max(1, int(top))]


def fvg_reject(side: str, level: float, candles_1h: list[list[float]], created_ts: float, max_wait: int = 3) -> tuple[str, str, str]:
    """Conferma del RIFIUTO sul 50% del FVG, con candele a 1 ora CHIUSE dopo la creazione dell'ordine.
    Short: una candela tocca il livello ma CHIUDE sotto (candela di prova); la candela SUCCESSIVA deve essere rossa e chiudere sotto il livello -> 'open'.
    Se una candela chiude oltre il livello (sopra per lo short) -> 'cancel'. Long: tutto al contrario (la successiva deve essere verde).
    Ritorna (verdetto 'wait'|'open'|'cancel', frase, fase 'cerco'|'prova')."""
    up = side == "long"
    test_i = None
    n = len(candles_1h)
    for i, c in enumerate(candles_1h):
        t = float(c[0])
        t = t / 1000.0 if t > 1e11 else t
        if t + 3600.0 <= created_ts - 3600.0 or t + 3600.0 <= created_ts:
            continue                                       # candela finita prima della creazione dell'ordine
        o, cl, h, l = c[1], c[2], c[3], c[4]
        beyond = cl < level if up else cl > level          # chiusura dalla parte SBAGLIATA del livello
        if test_i is None:
            touched = l <= level if up else h >= level
            if not touched:
                continue
            if beyond:
                return "cancel", "la candela a 1 ora ha chiuso %s il 50%% del FVG (%.6g): il prezzo non e' stato rifiutato, niente %s" % ("sotto" if up else "sopra", level, side), "cerco"
            test_i = i
            continue
        if beyond:
            return "cancel", "dopo la prova la candela ha chiuso %s il 50%% del FVG (%.6g): niente %s" % ("sotto" if up else "sopra", level, side), "prova"
        confirm = cl > o if up else cl < o                 # verde per il long, rossa per lo short
        if confirm:
            if i < n - 2:
                return "cancel", "conferma troppo vecchia (non entro in ritardo)", "prova"
            return "open", "rifiuto confermato: candela %s dopo la prova, chiusa %s il 50%% del FVG (%.6g)" % ("verde" if up else "rossa", "sopra" if up else "sotto", level), "prova"
        if i - test_i >= max_wait:
            return "cancel", "nessuna candela di conferma entro %d ore: annullo" % max_wait, "prova"
    if test_i is not None:
        return "wait", "il prezzo ha toccato il 50%% del FVG (%.6g) senza chiudere oltre: aspetto la candela %s di conferma" % (level, "verde" if up else "rossa"), "prova"
    return "wait", "aspetto che il prezzo tocchi il 50%% del FVG (%.6g)" % level, "cerco"


def fvg_pick(side: str, candles: list[list[float]], price: float, main: bool = False, max_dist: float = 0.0, tol: Optional[float] = None, lookback: int = 60) -> Optional[dict[str, float]]:
    """FVG di riferimento. main=False: come prima (il piu' recente). main=True: il FVG PRINCIPALE = il buco piu' grande (in ATR) delle ultime ore,
    nella direzione giusta, il cui 50% non e' ancora stato toccato dopo la sua formazione, entro max_dist dal prezzo (0 = senza limite)."""
    if not main:
        return fvg_ref(side, candles, price)
    a = atr(candles)
    cs = candles[:-1][-(lookback + 2):]
    if not a or a <= 0:
        return None
    tol = 0.5 * a if tol is None else tol           # senza indicazione: un po' di tolleranza (il prezzo e' appena arrivato sul livello)
    best, best_sz = None, 0.0
    for k in range(len(cs) - 1, 1, -1):
        if side == "short":
            lo, hi = cs[k][3], cs[k - 2][4]
        else:
            lo, hi = cs[k - 2][3], cs[k][4]
        if hi <= lo:
            continue
        mid = (lo + hi) / 2.0
        if side == "short":
            if mid <= price - tol or (max_dist > 0 and mid - price > max_dist) or any(cs[j][3] >= mid for j in range(k + 1, len(cs))):
                continue
        else:
            if mid >= price + tol or (max_dist > 0 and price - mid > max_dist) or any(cs[j][4] <= mid for j in range(k + 1, len(cs))):
                continue
        sz = (hi - lo) / a
        if sz >= 0.25 and sz > best_sz:
            best, best_sz = {"lo": lo, "hi": hi, "mid": mid}, sz
    return best


def target_zone(side: str, candles: list[list[float]], price: float, risk_dist: float, a: float, min_r: float = 1.5, max_r: float = 4.0,
                lookback: int = 250) -> Optional[dict[str, Any]]:
    """Obiettivo sulla prossima ZONA OPPOSTA: per lo short il primo supporto sotto il prezzo (FVG rialzista non ancora riempito o minimo di swing non violato),
    per il long la prima resistenza sopra. L'obiettivo sta 0,1 ATR PRIMA della zona. Vale solo se da' tra min_r e max_r volte il rischio. Sceglie la zona piu' vicina."""
    cs = candles[:-1][-lookback:]
    n = len(cs)
    if n < 20 or risk_dist <= 0 or a <= 0:
        return None
    cands: list[tuple[float, str]] = []
    for k in range(2, n):
        if side == "short":
            lo, hi = cs[k - 2][3], cs[k][4]                      # FVG rialzista: bordo alto = prima cosa che il prezzo incontra scendendo
            if hi > lo and hi < price and all(cs[j][4] > lo for j in range(k + 1, n)):
                cands.append((hi + 0.1 * a, "FVG rialzista"))
        else:
            lo, hi = cs[k][3], cs[k - 2][4]                      # FVG ribassista: bordo basso
            if hi > lo and lo > price and all(cs[j][3] < hi for j in range(k + 1, n)):
                cands.append((lo - 0.1 * a, "FVG ribassista"))
    for i in range(4, n - 4):
        if side == "short":
            v = cs[i][4]
            if v < price and v == min(x[4] for x in cs[i - 4:i + 5]) and all(cs[j][4] >= v for j in range(i + 1, n)):
                cands.append((v + 0.1 * a, "minimo di swing"))
        else:
            v = cs[i][3]
            if v > price and v == max(x[3] for x in cs[i - 4:i + 5]) and all(cs[j][3] <= v for j in range(i + 1, n)):
                cands.append((v - 0.1 * a, "massimo di swing"))
    best = None
    for tg, nm in cands:
        d = (price - tg) if side == "short" else (tg - price)
        r = d / risk_dist
        if min_r <= r <= max_r and (best is None or r < best["r"]):
            best = {"target": tg, "r": r, "why": "%s a %.6g" % (nm, tg)}
    return best
