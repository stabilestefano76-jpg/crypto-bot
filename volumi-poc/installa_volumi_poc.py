#!/usr/bin/env python3
"""Volumi e POC (Analisi e rischio, solo operazioni del desk, NON il Terminale). Due interruttori, entrambi SPENTI di base:
1) 'Conferma del volume': il bot apre solo se l'ultima candela a 4 ore chiusa ha un volume almeno 1,2 volte la media delle 20 precedenti.
2) 'Obiettivo al POC': il POC (Point of Control) e' il prezzo dove si e' scambiato piu' volume nelle ultime 180 candele a 4 ore (circa 30 giorni).
   Se il POC e' nella direzione dell'operazione e lontano almeno 1 volta il rischio, l'obiettivo diventa il POC (al massimo 2,5 volte il rischio).
   Altrimenti il bot non apre (nessun obiettivo realistico). Copie in _backups/prima_volumi_poc."""
import os, shutil
L = os.path.join("backend", "desk_logic.py"); S = os.path.join("backend", "server.py")
D = os.path.join("frontend", "app", "desk.tsx"); A = os.path.join("frontend", "src", "api.ts")
for p in (L, S, D, A):
    if not os.path.exists(p):
        raise SystemExit("STOP: lancia il comando dalla cartella crypto-bot (manca %s). Non tocco nulla." % p)
l, s, d, a = (open(p, encoding="utf-8").read() for p in (L, S, D, A))
if "poc_target" in l:
    raise SystemExit("Gia' installato. Non tocco nulla.")
if "limit_entry" not in s or "stop_struct" not in l:
    raise SystemExit("STOP: prima installa stop-struttura, fvg-tieni ed entrata-paziente. Non tocco nulla.")


def once(t, old, new, label):
    if t.count(old) != 1:
        raise SystemExit("STOP: punto da modificare non trovato o duplicato (%s). Non tocco nulla." % label)
    return t.replace(old, new)


l = once(l, '    "max_open": 3,\n', '    "max_open": 3,\n    "vol_confirm": False,        # apre solo con volume alto (ultima candela a 4 ore >= 1,2 x media)\n    "poc_target": False,         # obiettivo = POC del volume (ultimi ~30 giorni)\n', "default")
l = once(l, "def fvg_ref(side: str,", '''def vol_ok(candles_4h: list[list[float]], mult: float = 1.2, n: int = 20) -> tuple[bool, float]:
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


def fvg_ref(side: str,''', "funzioni")
s = once(s, '"stop_struct", "fvg_hold", "limit_entry"', '"stop_struct", "fvg_hold", "limit_entry", "vol_confirm", "poc_target"', "on/off")
s = once(s, '''        _, info = await _desk_fill(symbol, "buy" if side == "long" else "sell", price, cfg,
                                      quote_budget=pl["notional"] if side == "long" else None,
                                      base_qty=None if side == "long" else pl["notional"] / price)
        st_m, tg_m = DK.mirror_for_check(pl)''', '''        extra: list[str] = []
        if dc.get("poc_target") and pl.get("risk_pct_price"):
            _pr = DK.vprofile(frames["4h"])
            _rk = price * pl["risk_pct_price"] / 100.0
            _sg = 1 if side == "long" else -1
            if _pr and _sg * (_pr[0] - price) >= 1.0 * _rk:
                _td = min(_sg * (_pr[0] - price), 2.5 * _rk)
                if pl.get("real_target"):
                    _td = min(_td, price * pl["gain_pct_price"] / 100.0)
                _gf = _td / price
                pl["target"] = price * (1.0 + _gf) if side == "long" else price * (1.0 - _gf)
                pl["gain_pct_price"] = _gf * 100.0
                pl["rr"] = _td / _rk
                pl["expected_gain"] = pl["notional"] * (_gf - pl["cost_pct"] / 100.0)
                pl["poc"] = _pr[0]
            elif _pr:
                extra.append("POC (%.6g) non e' nella direzione giusta o e' a meno di 1 volta il rischio: nessun obiettivo realistico" % _pr[0])
        if dc.get("vol_confirm"):
            _vo, _vr = DK.vol_ok(frames["4h"])
            if not _vo:
                extra.append("volume basso: l'ultima candela a 4 ore ha %.1f volte la media (serve almeno 1,2)" % _vr)
        _, info = await _desk_fill(symbol, "buy" if side == "long" else "sell", price, cfg,
                                      quote_budget=pl["notional"] if side == "long" else None,
                                      base_qty=None if side == "long" else pl["notional"] / price)
        st_m, tg_m = DK.mirror_for_check(pl)''', "build1")
s = once(s, '''        pl["checks"] = {"ok": ev["ok"], "reasons": ev["reasons"]}
        plans[side] = pl''', '''        pl["checks"] = {"ok": ev["ok"] and not extra, "reasons": list(ev["reasons"]) + extra}
        plans[side] = pl''', "build2")
d = once(d, "          {autoField(\"Stop strutturale: distanza massima",
         '          <View style={styles.row}>\n            <Text style={styles.line}>Conferma del volume (volume alto)</Text>\n'
         '            <Switch value={!!st.config.vol_confirm} disabled={busy} onValueChange={(v) => setAuto({ vol_confirm: v })} testID="desk-vol-switch" />\n          </View>\n'
         '          <Text style={styles.note}>Acceso: il bot apre solo se l\'ultima candela a 4 ore ha un volume almeno 1,2 volte la media delle 20 precedenti.</Text>\n'
         '          <View style={styles.row}>\n            <Text style={styles.line}>Obiettivo al POC (zona di maggior volume)</Text>\n'
         '            <Switch value={!!st.config.poc_target} disabled={busy} onValueChange={(v) => setAuto({ poc_target: v })} testID="desk-poc-switch" />\n          </View>\n'
         '          <Text style={styles.note}>Acceso: il POC è il prezzo dove si è scambiato più volume nell\'ultimo mese circa. Se è nella direzione dell\'operazione e lontano almeno 1 volta il rischio, diventa l\'obiettivo (massimo 2,5 volte il rischio). Altrimenti il bot non apre.</Text>\n'
         '          {autoField("Stop strutturale: distanza massima', "ui")
a = once(a, "stop_struct?: boolean;", "stop_struct?: boolean; vol_confirm?: boolean; poc_target?: boolean;", "tipo")
os.makedirs("_backups/prima_volumi_poc", exist_ok=True)
for p in (L, S, D, A):
    shutil.copy(p, os.path.join("_backups/prima_volumi_poc", os.path.basename(p)))
for p, t in ((L, l), (S, s), (D, d), (A, a)):
    open(p, "w", encoding="utf-8").write(t)
print("Fatto. Ora git add/commit/push. I due interruttori partono SPENTI: accendili in Analisi e rischio.")
