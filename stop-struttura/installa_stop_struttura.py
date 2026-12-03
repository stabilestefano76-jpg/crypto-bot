#!/usr/bin/env python3
"""Stop strutturale (Analisi e rischio, solo le aperture del bot/Analisi, NON il Terminale).
Oggi lo stop sta all'ultimo massimo/minimo delle ultime 20 ore, ma mai piu' lontano di 2,5 volte l'ATR: quando la struttura
e' piu' lontana, lo stop finisce DENTRO la struttura e un semplice ritracciamento (che riempie un FVG senza rompere la struttura) lo prende.
Con l'interruttore acceso: lo stop va oltre l'ultimo massimo (short) / minimo (long) delle ultime 30 ore, fino a un massimo di
'Stop massimo in ATR' (parte da 4). L'importo si riduce da solo per tenere lo stesso rischio in USDC; l'obiettivo si allontana
per mantenere almeno 1,6 volte il rischio. Parte SPENTO. Lancialo dalla cartella crypto-bot. Copie in _backups/prima_stop_struttura."""
import os, shutil
L = os.path.join("backend", "desk_logic.py"); S = os.path.join("backend", "server.py")
D = os.path.join("frontend", "app", "desk.tsx"); A = os.path.join("frontend", "src", "api.ts")
for p in (L, S, D, A):
    if not os.path.exists(p):
        raise SystemExit("STOP: lancia il comando dalla cartella crypto-bot (manca %s). Non tocco nulla." % p)
l, s, d, a = (open(p, encoding="utf-8").read() for p in (L, S, D, A))
if "stop_struct" in l:
    raise SystemExit("Gia' installato. Non tocco nulla.")


def once(t, old, new, label):
    if t.count(old) != 1:
        raise SystemExit("STOP: punto da modificare non trovato o duplicato (%s). Non tocco nulla." % label)
    return t.replace(old, new)


def once_any(t, olds, news, label):
    for o, n in zip(olds, news):
        if t.count(o) == 1:
            return t.replace(o, n)
    raise SystemExit("STOP: punto da modificare non trovato o duplicato (%s). Non tocco nulla." % label)


# ---- desk_logic.py
l = once(l, '    "max_open": 3,\n', '    "max_open": 3,\n    "stop_struct": False,        # stop oltre la struttura (ultimo massimo/minimo di 30 ore) invece del limite di 2,5 ATR\n    "stop_max_atr": 4.0,         # con lo stop strutturale: distanza massima dello stop, in ATR\n', "default")
l = once(l, '"max_open": (1, 6),', '"max_open": (1, 6), "stop_max_atr": (2.5, 8.0),', "limiti")
l = once(l, "              max_loss_usdc: Optional[float] = None, hold_days: float = 2.0, target_atr: float = 4.0) -> dict[str, Any]:",
         "              max_loss_usdc: Optional[float] = None, hold_days: float = 2.0, target_atr: float = 4.0,\n              max_stop_atr: float = 2.5, lookback: int = 20) -> dict[str, Any]:", "firma")
OLD = '''    lows = [c[4] for c in candles_1h[-20:]]
    highs = [c[3] for c in candles_1h[-20:]]
    # stop = ultimo minimo/massimo di 20 candele, ma sempre tra 1,5 e 2,5 volte l'ATR dal prezzo
    # (ne' troppo stretto, ne' cosi' lontano da rendere il rischio/rendimento inutile)
    if side == "long":
        d = price - (min(lows) - 0.2 * atr_val)
        d = max(1.5 * atr_val, min(d, 2.5 * atr_val))
        stop, target = price - d, price + target_atr * atr_val
    else:
        d = (max(highs) + 0.2 * atr_val) - price
        d = max(1.5 * atr_val, min(d, 2.5 * atr_val))
        stop, target = price + d, price - target_atr * atr_val
'''
NEW = '''    lows = [c[4] for c in candles_1h[-lookback:]]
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
'''
l = once(l, OLD, NEW, "stop")
# ---- server.py: solo il piano di Analisi e rischio (non il Terminale)
CALL_TAIL = ('                          max_loss_usdc=s["max_loss_usdc"] if s["check_max_loss"] else None)\n'
             '        _, info = await _desk_fill(symbol, "buy" if side == "long" else "sell", price, cfg,\n')
CALL_TAIL2 = ('                          max_loss_usdc=None)\n'
              '        _, info = await _desk_fill(symbol, "buy" if side == "long" else "sell", price, cfg,\n')
ADD = ('                          max_stop_atr=(float(dc.get("stop_max_atr") or 4.0) if dc.get("stop_struct") else 2.5), lookback=(30 if dc.get("stop_struct") else 20))\n'
       '        _, info = await _desk_fill(symbol, "buy" if side == "long" else "sell", price, cfg,\n')
s = once_any(s, [CALL_TAIL, CALL_TAIL2],
             [CALL_TAIL.replace(')\n        _, info', ',\n' + ADD.split('\n')[0] + '\n        _, info', 1).replace('\n' + ADD.split('\n')[0] + '\n', '\n' + ADD.split('\n')[0] + '\n'),
              CALL_TAIL2.replace(')\n        _, info', ',\n' + ADD.split('\n')[0] + '\n        _, info', 1)], "chiamata")
for old, new in (('for k in ("auto_enabled", "be_after_tp1", "scan_enabled", "rank_on"):', 'for k in ("auto_enabled", "be_after_tp1", "scan_enabled", "rank_on", "stop_struct"):'),
                 ('for k in ("auto_enabled", "be_after_tp1", "scan_enabled"):', 'for k in ("auto_enabled", "be_after_tp1", "scan_enabled", "stop_struct"):')):
    if s.count(old) == 1:
        s = s.replace(old, new); break
else:
    raise SystemExit("STOP: elenco impostazioni on/off non trovato. Non tocco nulla.")
# ---- desk.tsx
d = once(d, "max_open: String(s.config.max_open), ", "max_open: String(s.config.max_open), stop_max_atr: String(s.config.stop_max_atr ?? 4), ", "iniziale")
d = once(d, '          {autoField("Posizioni aperte insieme (massimo, da 1 a 6)", "max_open")}\n',
         '          {autoField("Posizioni aperte insieme (massimo, da 1 a 6)", "max_open")}\n'
         '          {autoField("Stop strutturale: distanza massima dello stop (in ATR, da 2,5 a 8)", "stop_max_atr")}\n', "campo")
d = once(d, '            <Switch value={st.config.be_after_tp1} disabled={busy} onValueChange={(v) => setAuto({ be_after_tp1: v })} testID="desk-be-switch" />\n          </View>\n',
         '            <Switch value={st.config.be_after_tp1} disabled={busy} onValueChange={(v) => setAuto({ be_after_tp1: v })} testID="desk-be-switch" />\n          </View>\n'
         '          <View style={styles.row}>\n            <Text style={styles.line}>Stop strutturale (oltre l\'ultimo massimo/minimo)</Text>\n'
         '            <Switch value={!!st.config.stop_struct} disabled={busy} onValueChange={(v) => setAuto({ stop_struct: v })} testID="desk-struct-switch" />\n          </View>\n'
         '          <Text style={styles.note}>Acceso: lo stop va oltre l\'ultimo massimo (short) o minimo (long) delle ultime 30 ore, fino alla distanza massima qui sotto, così un ritracciamento che non rompe la struttura non lo prende. L\'importo si riduce da solo per tenere lo stesso rischio, e l\'obiettivo si allontana (almeno 1,6 volte il rischio). Vale per le nuove operazioni; quelle già aperte non cambiano.</Text>\n', "ui")
a = once(a, "be_after_tp1: boolean;", "be_after_tp1: boolean; stop_struct?: boolean; stop_max_atr?: number;", "tipo")
os.makedirs("_backups/prima_stop_struttura", exist_ok=True)
for p in (L, S, D, A):
    shutil.copy(p, os.path.join("_backups/prima_stop_struttura", os.path.basename(p)))
for p, t in ((L, l), (S, s), (D, d), (A, a)):
    open(p, "w", encoding="utf-8").write(t)
print("Fatto. Ora git add/commit/push. Lo stop strutturale parte SPENTO: accendilo in Analisi e rischio.")
