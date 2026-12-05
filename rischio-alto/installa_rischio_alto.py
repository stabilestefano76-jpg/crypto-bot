#!/usr/bin/env python3
"""Rischio per operazione piu' alto (SOLO simulazione: Analisi e rischio e Terminale). Fa due cose:
1) il limite del campo 'Rischio per operazione (% del capitale)' sale da 3% a 6% (il valore di partenza resta quello che hai ora);
2) la simulazione non usa piu' il campo 'Perdita massima possibile per operazione (USDC)' di Trading reale (il tetto di 1,5 USDC),
   che oggi taglia ogni operazione a circa 1,5 USDC di rischio qualunque percentuale tu metta. Quel campo resta com'e' per le strategie con soldi veri.
Il rischio totale massimo e la perdita massima al giorno restano attivi. Copie in _backups/prima_rischio_alto."""
import os, shutil
L = os.path.join("backend", "desk_logic.py"); S = os.path.join("backend", "server.py"); D = os.path.join("frontend", "app", "desk.tsx")
for p in (L, S, D):
    if not os.path.exists(p):
        raise SystemExit("STOP: lancia il comando dalla cartella crypto-bot (manca %s). Non tocco nulla." % p)
l, s, d = (open(p, encoding="utf-8").read() for p in (L, S, D))
if '"auto_risk_pct": (0.1, 6.0)' in l:
    raise SystemExit("Gia' installato. Non tocco nulla.")
CAP = 's["max_loss_usdc"] if s["check_max_loss"] else None'
n = s.count(CAP)
if n not in (0, 2):
    raise SystemExit("STOP: trovati %d punti del tetto di perdita invece di 2. Non tocco nulla." % n)
if '"risk_pct": (0.1, 3.0)' not in l or '"auto_risk_pct": (0.1, 3.0)' not in l:
    raise SystemExit("STOP: limiti del rischio non trovati. Non tocco nulla.")
if d.count("da 0,1 a 3)") != 1:
    raise SystemExit("STOP: etichetta del rischio non trovata. Non tocco nulla.")
l = l.replace('"risk_pct": (0.1, 3.0)', '"risk_pct": (0.1, 6.0)').replace('"auto_risk_pct": (0.1, 3.0)', '"auto_risk_pct": (0.1, 6.0)')
s = s.replace(CAP, "None")
d = d.replace("da 0,1 a 3)", "da 0,1 a 6)")
os.makedirs("_backups/prima_rischio_alto", exist_ok=True)
for p in (L, S, D):
    shutil.copy(p, os.path.join("_backups/prima_rischio_alto", os.path.basename(p)))
for p, t in ((L, l), (S, s), (D, d)):
    open(p, "w", encoding="utf-8").write(t)
print("Fatto (tetto di perdita tolto da %d punti della simulazione). Ora git add/commit/push." % n)
