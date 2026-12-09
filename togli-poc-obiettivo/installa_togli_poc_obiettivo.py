#!/usr/bin/env python3
"""Toglie 'Obiettivo al POC' dal bot principale (pagina Analisi e rischio): l'interruttore sparisce e il controllo non agisce piu' (nemmeno se era rimasto acceso).
Il resto (conferma volume, strategia POC in 'Strategie in test') non cambia. Copie in _backups/prima_togli_poc."""
import os, re, shutil
S = os.path.join("backend", "server.py"); D = os.path.join("frontend", "app", "desk.tsx")
for p in (S, D):
    if not os.path.exists(p):
        raise SystemExit("STOP: lancia il comando dalla cartella crypto-bot (manca %s). Non tocco nulla." % p)
s, d = (open(p, encoding="utf-8").read() for p in (S, D))
OLD = '        if dc.get("poc_target") and pl.get("risk_pct_price"):\n'
if "if False and dc.get(\"poc_target\")" in s:
    raise SystemExit("Gia' installato. Non tocco nulla.")
if s.count(OLD) != 1:
    raise SystemExit("STOP: controllo del POC non trovato esattamente una volta. Non tocco nulla.")
pat = re.compile(r'[ ]*<View style=\{styles\.row\}>\n[ ]*<Text style=\{styles\.line\}>Obiettivo al POC[^\n]*</Text>\n[ ]*<Switch[^\n]*desk-poc-switch[^\n]*/>\n[ ]*</View>\n[ ]*<Text style=\{styles\.note\}>[^\n]*</Text>\n')
if len(pat.findall(d)) != 1:
    raise SystemExit("STOP: interruttore del POC nella pagina non trovato esattamente una volta. Non tocco nulla.")
s = s.replace(OLD, '        if False and dc.get("poc_target") and pl.get("risk_pct_price"):  # POC come obiettivo tolto\n')
d = pat.sub("", d)
os.makedirs("_backups/prima_togli_poc", exist_ok=True)
for p in (S, D):
    shutil.copy(p, os.path.join("_backups/prima_togli_poc", os.path.basename(p) + ".bak"))
for p, t in ((S, s), (D, d)):
    open(p, "w", encoding="utf-8").write(t)
print("Fatto. Ora git add/commit/push.")
