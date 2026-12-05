#!/usr/bin/env python3
"""Strategie in test: nuova pagina con la strategia 'POC: rottura e ritest' (simulazione separata, nessun ordine vero).
Aggiunge: backend/test_lab.py, un blocco in server.py, la pagina tests.tsx, i tipi in api.ts e il bottone 'Strategie in test' nella Home.
Copie di sicurezza in _backups/prima_strategie_test."""
import os, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.join("backend", "server.py"); A = os.path.join("frontend", "src", "api.ts"); H = os.path.join("frontend", "app", "(tabs)", "index.tsx")
TL = os.path.join("backend", "test_lab.py"); TS = os.path.join("frontend", "app", "tests.tsx")
for p in (S, A, H, os.path.join("backend", "desk_logic.py")):
    if not os.path.exists(p):
        raise SystemExit("STOP: lancia il comando dalla cartella crypto-bot (manca %s). Non tocco nulla." % p)
s, a, h = (open(p, encoding="utf-8").read() for p in (S, A, H))
if "STRATEGIE IN TEST" in s:
    raise SystemExit("Gia' installato. Non tocco nulla.")
if "def typical_move" not in open(os.path.join("backend", "desk_logic.py"), encoding="utf-8").read() or "def vprofile" not in open(os.path.join("backend", "desk_logic.py"), encoding="utf-8").read():
    raise SystemExit("STOP: prima servono i pacchetti 'obiettivo realistico' e 'volumi e POC'. Non tocco nulla.")
anchors = [(s, "    desk_task = asyncio.create_task(desk_loop())\n"), (s, "    desk_task.cancel()\n"), (s, "app.include_router(api)\n"),
           (h, '  { t: "Terminale", icon: "terminal", route: "/terminal" },\n')]
for t, an in anchors:
    if t.count(an) != 1:
        raise SystemExit("STOP: punto di aggancio non trovato esattamente una volta (%r). Non tocco nulla." % an.strip()[:50])
blk = open(os.path.join(HERE, "server_block.py.txt"), encoding="utf-8").read()
apb = open(os.path.join(HERE, "api_block.ts.txt"), encoding="utf-8").read()
s = s.replace("    desk_task = asyncio.create_task(desk_loop())\n", "    desk_task = asyncio.create_task(desk_loop())\n    tst_task = asyncio.create_task(tst_loop())\n")
s = s.replace("    desk_task.cancel()\n", "    desk_task.cancel()\n    tst_task.cancel()\n")
s = s.replace("app.include_router(api)\n", blk + "\napp.include_router(api)\n")
a = a.rstrip("\n") + "\n" + apb
h = h.replace('  { t: "Terminale", icon: "terminal", route: "/terminal" },\n', '  { t: "Terminale", icon: "terminal", route: "/terminal" },\n  { t: "Strategie in test", icon: "flask", route: "/tests" },\n')
os.makedirs("_backups/prima_strategie_test", exist_ok=True)
for p in (S, A, H):
    shutil.copy(p, os.path.join("_backups/prima_strategie_test", os.path.basename(p) + ".bak"))
shutil.copy(os.path.join(HERE, "backend_new", "test_lab.py"), TL)
shutil.copy(os.path.join(HERE, "tests.tsx"), TS)
for p, t in ((S, s), (A, a), (H, h)):
    open(p, "w", encoding="utf-8").write(t)
print("Fatto. Ora git add/commit/push.")
