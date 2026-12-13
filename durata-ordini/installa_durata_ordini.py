#!/usr/bin/env python3
"""Durata degli ordini in attesa regolabile (oggi fissa a 12 ore). Nuovo campo in 'Analisi e rischio': 'Durata ordine in attesa (ore, da 4 a 96)'.
Di partenza resta 12 ore. Vale per i NUOVI ordini; quelli gia' in attesa tengono la scadenza che hanno. Copie in _backups/prima_durata_ordini."""
import os, shutil
L = os.path.join("backend", "desk_logic.py"); S = os.path.join("backend", "server.py"); A = os.path.join("frontend", "src", "api.ts"); D = os.path.join("frontend", "app", "desk.tsx")
for p in (L, S, A, D):
    if not os.path.exists(p):
        raise SystemExit("STOP: lancia il comando dalla cartella crypto-bot (manca %s). Non tocco nulla." % p)
l, s, a, d = (open(p, encoding="utf-8").read() for p in (L, S, A, D))
if '"pend_hours"' in l:
    raise SystemExit("Gia' installato. Non tocco nulla.")
CHK = [("limiti-default", l, '    "stop_max_atr": 4.0, '), ("limiti-tabella", l, 'CFG_LIMITS = {"risk_pct": (0.1, 6.0), '),
       ("scadenza", s, '"expires_ts": now + PEND_HOURS * 3600, '), ("evento", s, 'Scade tra %d ore." % (bias, fv["mid"], price, int(PEND_HOURS)))'),
       ("tipi", a, "stop_max_atr?: number;"), ("campi-iniziali", d, 'stop_max_atr: String(s.config.stop_max_atr ?? 4), '),
       ("pagina", d, '          {autoField("Stop strutturale: distanza massima dello stop (in ATR, da 2,5 a 8)", "stop_max_atr")}\n')]
for name, t, an in CHK:
    if t.count(an) != 1:
        raise SystemExit("STOP: punto di aggancio '%s' non trovato esattamente una volta. Non tocco nulla." % name)
l = l.replace('    "stop_max_atr": 4.0, ', '    "pend_hours": 12.0,          # durata degli ordini in attesa (ore)\n    "stop_max_atr": 4.0, ')
l = l.replace('CFG_LIMITS = {"risk_pct": (0.1, 6.0), ', 'CFG_LIMITS = {"pend_hours": (4.0, 96.0), "risk_pct": (0.1, 6.0), ')
s = s.replace('"expires_ts": now + PEND_HOURS * 3600, ', '"expires_ts": now + float(dc.get("pend_hours") or PEND_HOURS) * 3600, ')
s = s.replace('Scade tra %d ore." % (bias, fv["mid"], price, int(PEND_HOURS)))', 'Scade tra %d ore." % (bias, fv["mid"], price, int(float(dc.get("pend_hours") or PEND_HOURS))))')
a = a.replace("stop_max_atr?: number;", "stop_max_atr?: number; pend_hours?: number;")
d = d.replace('stop_max_atr: String(s.config.stop_max_atr ?? 4), ', 'stop_max_atr: String(s.config.stop_max_atr ?? 4), pend_hours: String(s.config.pend_hours ?? 12), ')
NEW = '          {autoField("Durata ordine in attesa (ore, da 4 a 96)", "pend_hours")}\n'
d = d.replace('          {autoField("Stop strutturale: distanza massima dello stop (in ATR, da 2,5 a 8)", "stop_max_atr")}\n', NEW + '          {autoField("Stop strutturale: distanza massima dello stop (in ATR, da 2,5 a 8)", "stop_max_atr")}\n')
os.makedirs("_backups/prima_durata_ordini", exist_ok=True)
for p in (L, S, A, D):
    shutil.copy(p, os.path.join("_backups/prima_durata_ordini", os.path.basename(p) + ".bak"))
for p, t in ((L, l), (S, s), (A, a), (D, d)):
    open(p, "w", encoding="utf-8").write(t)
print("Fatto. Ora git add/commit/push; poi scrivi la durata in Analisi e rischio e premi Salva.")
