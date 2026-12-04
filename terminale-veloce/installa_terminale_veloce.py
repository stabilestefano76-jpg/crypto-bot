#!/usr/bin/env python3
"""Terminale veloce: il Terminale (strategie su grafici a 4 ore e 1 giorno) ha stop e obiettivi da giorni/settimane (es. Bitcoin stop -15%, obiettivo -25%).
Con questo limite il Terminale scarta i segnali il cui OBIETTIVO e' piu' lontano del movimento tipico reale di quella moneta
(mediana, nelle ultime settimane) entro N ore (di base 48). Resta il Terminale con le sue strategie, ma solo per i segnali realistici nel breve.
Interruttore 'Terminale: solo obiettivi realistici' in Analisi e rischio, di base ACCESO. Copie in _backups/prima_terminale_veloce."""
import os, shutil
L = os.path.join("backend", "desk_logic.py"); S = os.path.join("backend", "server.py")
D = os.path.join("frontend", "app", "desk.tsx"); A = os.path.join("frontend", "src", "api.ts")
for p in (L, S, D, A):
    if not os.path.exists(p):
        raise SystemExit("STOP: lancia il comando dalla cartella crypto-bot (manca %s). Non tocco nulla." % p)
l, s, d, a = (open(p, encoding="utf-8").read() for p in (L, S, D, A))
if "term_limit" in l:
    raise SystemExit("Gia' installato. Non tocco nulla.")
if "def fvg_ref" not in l or "stop_struct" not in l or "limit_entry" not in s:
    raise SystemExit("STOP: prima installa stop-struttura, fvg-tieni ed entrata-paziente. Non tocco nulla.")


def once(t, old, new, label):
    if t.count(old) != 1:
        raise SystemExit("STOP: punto da modificare non trovato o duplicato (%s). Non tocco nulla." % label)
    return t.replace(old, new)


l = once(l, '    "max_open": 3,\n', '    "max_open": 3,\n    "term_limit": True,          # Terminale: scarta i segnali con obiettivo oltre il movimento tipico reale\n    "term_hours": 48.0,          # su quante ore si misura il movimento tipico\n', "default")
l = once(l, '"max_open": (1, 6),', '"max_open": (1, 6), "term_hours": (12.0, 168.0),', "limiti")
if "def typical_move" not in l:
    l = once(l, "def fvg_ref(side: str,", '''def typical_move(side: str, candles: list[list[float]], hours: int, last: int = 300) -> Optional[float]:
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


def fvg_ref(side: str,''', "funzione")
s = once(s, '"stop_struct", "fvg_hold", "limit_entry"', '"stop_struct", "fvg_hold", "limit_entry", "term_limit"', "on/off")
s = once(s, '''    sigs = LAB.live_signals(frames, qualified, price)
    best, why = LAB.choose(sigs, float(cfg.sim_fee_pct))
''', '''    sigs = LAB.live_signals(frames, qualified, price)
    far_txt: list[str] = []
    if dc.get("term_limit") and sigs:
        try:
            _c1 = await _desk_candles(symbol, "1h")
            _keep = []
            for _sg in sigs:
                _sd = "long" if _sg["side"] == 1 else "short"
                _tm = DK.typical_move(_sd, _c1, int(float(dc.get("term_hours") or 48)))
                _dist = abs(float(_sg["target"]) - price) / price
                if _tm and _dist > _tm:
                    far_txt.append("%s: obiettivo a %.1f%% ma in %d ore %s si muove di solito %.1f%%: troppo lento, non entro" % (
                        _sg["q"]["name"], _dist * 100.0, int(float(dc.get("term_hours") or 48)), symbol.replace("USDC", ""), _tm * 100.0))
                else:
                    _keep.append(_sg)
            sigs = _keep
        except Exception:  # noqa: BLE001
            pass
    best, why = LAB.choose(sigs, float(cfg.sim_fee_pct))
    if not best and far_txt:
        why = list(far_txt[:3]) + list(why or [])
''', "analisi")
d = once(d, "max_open: String(s.config.max_open), ", "max_open: String(s.config.max_open), term_hours: String(s.config.term_hours ?? 48), ", "iniziale")
d = once(d, "          {autoField(\"Stop strutturale: distanza massima",
         '          <View style={styles.row}>\n            <Text style={styles.line}>Terminale: solo obiettivi realistici</Text>\n'
         '            <Switch value={st.config.term_limit !== false} disabled={busy} onValueChange={(v) => setAuto({ term_limit: v })} testID="desk-term-switch" />\n          </View>\n'
         '          <Text style={styles.note}>Acceso: il Terminale (strategie su grafici lunghi) apre solo se il suo obiettivo non è più lontano del movimento tipico reale della moneta nelle ore indicate qui sotto. Spento: come prima.</Text>\n'
         '          {autoField("Terminale: ore su cui misurare il movimento tipico (da 12 a 168)", "term_hours")}\n'
         '          {autoField("Stop strutturale: distanza massima', "ui")
a = once(a, "stop_struct?: boolean;", "stop_struct?: boolean; term_limit?: boolean; term_hours?: number;", "tipo")
os.makedirs("_backups/prima_terminale_veloce", exist_ok=True)
for p in (L, S, D, A):
    shutil.copy(p, os.path.join("_backups/prima_terminale_veloce", os.path.basename(p)))
for p, t in ((L, l), (S, s), (D, d), (A, a)):
    open(p, "w", encoding="utf-8").write(t)
print("Fatto. Ora git add/commit/push. Il limite del Terminale parte ACCESO (puoi spegnerlo in Analisi e rischio).")
