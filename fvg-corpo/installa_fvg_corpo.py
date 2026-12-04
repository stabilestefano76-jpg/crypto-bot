#!/usr/bin/env python3
"""Correzione: la regola del FVG deve contare solo la CHIUSURA (il corpo) delle candele a 1 ora, mai le ombre.
Prima: la sicurezza (1,5 volte lo stop) guardava il prezzo del momento, quindi un'ombra lunga chiudeva l'operazione.
Ora (solo operazioni nuove del bot con la regola del FVG accesa):
 - lo stop scatta solo quando una candela a 1 ora CHIUDE oltre il livello (50% del FVG se c'e', altrimenti lo stop stesso);
 - la sicurezza contro i crolli improvvisi sale a 2,5 volte la distanza dello stop (sotto questo limite le ombre non contano).
Copie in _backups/prima_fvg_corpo."""
import os, shutil
L = os.path.join("backend", "desk_logic.py"); S = os.path.join("backend", "server.py")
for p in (L, S):
    if not os.path.exists(p):
        raise SystemExit("STOP: lancia il comando dalla cartella crypto-bot (manca %s). Non tocco nulla." % p)
l, s = (open(p, encoding="utf-8").read() for p in (L, S))
if "fvg_corpo" in l:
    raise SystemExit("Gia' installato. Non tocco nulla.")
if "def fvg_hold" not in l:
    raise SystemExit("STOP: prima installa il pacchetto fvg-tieni. Non tocco nulla.")


def once(t, old, new, label):
    if t.count(old) != 1:
        raise SystemExit("STOP: punto da modificare non trovato o duplicato (%s). Non tocco nulla." % label)
    return t.replace(old, new)


l = once(l, "def fvg_hold(side: str, mid: float, last_close: float, cur: float, stop: float, fill: float, emergency_r: float = 1.5) -> bool:",
         "def fvg_hold(side: str, mid: float, last_close: float, cur: float, stop: float, fill: float, emergency_r: float = 2.5) -> bool:  # fvg_corpo", "firma")
s = once(s, '''        if dc.get("fvg_hold") and auto:
            try:
                _fv = DK.fvg_ref(side, await _desk_candles(symbol, "1h"), price)
            except Exception:  # noqa: BLE001
                _fv = None
''', '''        if dc.get("fvg_hold") and auto:
            doc["fvg_hold"] = True
            try:
                _fv = DK.fvg_ref(side, await _desk_candles(symbol, "1h"), price)
            except Exception:  # noqa: BLE001
                _fv = None
''', "apertura")
s = once(s, 'if hit == "stop" and p.get("fvg_mid") and not p.get("tp1_done")', 'if hit == "stop" and (p.get("fvg_mid") or p.get("fvg_hold")) and not p.get("tp1_done")', "condizione")
s = once(s, 'DK.fvg_hold(p["side"], float(p["fvg_mid"]), float(_c1[-2][2]),', 'DK.fvg_hold(p["side"], float(p.get("fvg_mid") or p["stop"]), float(_c1[-2][2]),', "livello")
s = once(s, "non ha chiuso oltre il 50%% del FVG (%.6g): e' un ritracciamento, resto aperto (uscita di emergenza oltre 1,5 volte lo stop).\" % float(p[\"fvg_mid\"])",
         "non ha chiuso oltre il livello (%.6g): conta solo la chiusura, non le ombre. Resto aperto (uscita di emergenza oltre 2,5 volte lo stop).\" % float(p.get(\"fvg_mid\") or p[\"stop\"])", "messaggio")
os.makedirs("_backups/prima_fvg_corpo", exist_ok=True)
for p in (L, S):
    shutil.copy(p, os.path.join("_backups/prima_fvg_corpo", os.path.basename(p)))
for p, t in ((L, l), (S, s)):
    open(p, "w", encoding="utf-8").write(t)
print("Fatto. Ora git add/commit/push.")
