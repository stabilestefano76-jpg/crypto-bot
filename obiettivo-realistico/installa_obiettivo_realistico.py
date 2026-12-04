#!/usr/bin/env python3
"""Obiettivo realistico (Analisi e rischio, solo operazioni del desk, NON il Terminale).
Il bot guarda quanto si e' mosso DAVVERO il prezzo di quella moneta nelle ultime settimane: per ogni finestra di N ore (di base 24)
misura di quanto e' andato nella tua direzione (short: giu', long: su) e prende la MEDIANA. L'obiettivo non puo' essere piu' lontano di quel movimento.
Se con quell'obiettivo il rapporto guadagno/rischio resta sotto il minimo dei controlli prima di entrare, il bot NON apre
(vedi 'Controlli prima di entrare' -> rischio/rendimento minimo). Parte SPENTO. Copie in _backups/prima_obiettivo_realistico."""
import os, shutil
L = os.path.join("backend", "desk_logic.py"); S = os.path.join("backend", "server.py")
D = os.path.join("frontend", "app", "desk.tsx"); A = os.path.join("frontend", "src", "api.ts")
for p in (L, S, D, A):
    if not os.path.exists(p):
        raise SystemExit("STOP: lancia il comando dalla cartella crypto-bot (manca %s). Non tocco nulla." % p)
l, s, d, a = (open(p, encoding="utf-8").read() for p in (L, S, D, A))
if "real_target" in l:
    raise SystemExit("Gia' installato. Non tocco nulla.")


def once(t, old, new, label):
    if t.count(old) != 1:
        raise SystemExit("STOP: punto da modificare non trovato o duplicato (%s). Non tocco nulla." % label)
    return t.replace(old, new)


l = once(l, '    "max_open": 3,\n', '    "max_open": 3,\n    "real_target": False,        # obiettivo non oltre il movimento tipico reale della moneta\n    "real_hours": 24.0,          # su quante ore si misura il movimento tipico\n', "default")
l = once(l, '"max_open": (1, 6),', '"max_open": (1, 6), "real_hours": (4.0, 72.0),', "limiti")
l = once(l, "def fvg_ref(side: str,", '''def typical_move(side: str, candles: list[list[float]], hours: int, last: int = 300) -> Optional[float]:
    """Movimento tipico REALE (mediana) nella direzione dell'operazione entro 'hours' ore, come frazione del prezzo.
    Per ogni candela chiusa: short = chiusura meno il minimo delle ore dopo; long = massimo delle ore dopo meno la chiusura."""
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


def fvg_ref(side: str,''', "funzione")
# server.py: wrapper del piano
s = once(s, '''    pl = DK.risk_plan(side, price, candles_1h, atr_val, **kw)
    rr = _crus_rr.get("rr")''', '''    real_h = kw.pop("real_hours", 0)
    pl = DK.risk_plan(side, price, candles_1h, atr_val, **kw)
    rr = _crus_rr.get("rr")''', "wrapper1")
s = once(s, '''        pl["expected_gain"] = pl["notional"] * (gain_frac - pl["cost_pct"] / 100.0)
    return pl
''', '''        pl["expected_gain"] = pl["notional"] * (gain_frac - pl["cost_pct"] / 100.0)
    if real_h and pl.get("risk_pct_price"):
        tm = DK.typical_move(side, candles_1h, int(real_h))
        if tm and tm > 0 and pl["gain_pct_price"] / 100.0 > tm:
            gain_frac = tm
            pl["target"] = price * (1.0 + gain_frac) if side == "long" else price * (1.0 - gain_frac)
            pl["gain_pct_price"] = gain_frac * 100.0
            pl["rr"] = gain_frac / (pl["risk_pct_price"] / 100.0)
            pl["expected_gain"] = pl["notional"] * (gain_frac - pl["cost_pct"] / 100.0)
            pl["real_target"] = True
    return pl
''', "wrapper2")
s = once(s, 'max_stop_atr=(float(dc.get("stop_max_atr") or 4.0) if dc.get("stop_struct") else 2.5), lookback=(30 if dc.get("stop_struct") else 20))',
         'max_stop_atr=(float(dc.get("stop_max_atr") or 4.0) if dc.get("stop_struct") else 2.5), lookback=(30 if dc.get("stop_struct") else 20),\n                          real_hours=(float(dc.get("real_hours") or 24.0) if dc.get("real_target") else 0))', "caller")
s = once(s, '"stop_struct", "fvg_hold", "limit_entry"):', '"stop_struct", "fvg_hold", "limit_entry", "real_target"):', "on/off")
d = once(d, "max_open: String(s.config.max_open), ", "max_open: String(s.config.max_open), real_hours: String(s.config.real_hours ?? 24), ", "iniziale")
d = once(d, "          {autoField(\"Stop strutturale: distanza massima",
         '          <View style={styles.row}>\n            <Text style={styles.line}>Obiettivo realistico (non oltre il movimento tipico)</Text>\n'
         '            <Switch value={!!st.config.real_target} disabled={busy} onValueChange={(v) => setAuto({ real_target: v })} testID="desk-real-switch" />\n          </View>\n'
         '          <Text style={styles.note}>Acceso: il bot misura di quanto si muove davvero quella moneta (mediana nelle ultime settimane) nelle ore indicate qui sotto, e non mette l\'obiettivo più lontano. Se così il guadagno resta troppo piccolo rispetto al rischio (vedi il minimo in "Controlli prima di entrare"), non apre.</Text>\n'
         '          {autoField("Ore su cui misurare il movimento tipico (da 4 a 72)", "real_hours")}\n'
         '          {autoField("Stop strutturale: distanza massima', "ui")
a = once(a, "stop_struct?: boolean;", "stop_struct?: boolean; real_target?: boolean; real_hours?: number;", "tipo")
os.makedirs("_backups/prima_obiettivo_realistico", exist_ok=True)
for p in (L, S, D, A):
    shutil.copy(p, os.path.join("_backups/prima_obiettivo_realistico", os.path.basename(p)))
for p, t in ((L, l), (S, s), (D, d), (A, a)):
    open(p, "w", encoding="utf-8").write(t)
print("Fatto. Ora git add/commit/push. L'obiettivo realistico parte SPENTO: accendilo in Analisi e rischio.")
