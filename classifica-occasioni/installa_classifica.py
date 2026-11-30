#!/usr/bin/env python3
"""Classifica delle occasioni (Analisi e rischio): quando il bot ha piu' occasioni che posti liberi, apre prima le migliori.
Punteggio = guadagno atteso netto / capitale impegnato / ore in cui il capitale resta bloccato (ore tipiche dalle tue operazioni chiuse),
pesato dalla forza del segnale. Parte SPENTO. Lancialo dalla cartella crypto-bot. Copie in _backups/prima_classifica."""
import os, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
L = os.path.join("backend", "desk_logic.py"); S = os.path.join("backend", "server.py")
D = os.path.join("frontend", "app", "desk.tsx"); A = os.path.join("frontend", "src", "api.ts")
for p in (L, S, D, A):
    if not os.path.exists(p):
        raise SystemExit("STOP: lancia il comando dalla cartella crypto-bot (manca %s). Non tocco nulla." % p)
l, s, d, a = (open(p, encoding="utf-8").read() for p in (L, S, D, A))
if "rank_on" in l:
    raise SystemExit("Gia' installato. Non tocco nulla.")


def once(t, old, new, label):
    if t.count(old) != 1:
        raise SystemExit("STOP: punto da modificare non trovato o duplicato (%s). Non tocco nulla." % label)
    return t.replace(old, new)


new_fn = open(os.path.join(HERE, "files", "auto_pass.py"), encoding="utf-8").read()
l = once(l, '    "be_after_tp1": True,        # dopo il primo lotto lo stop va a pareggio\n',
         '    "be_after_tp1": True,        # dopo il primo lotto lo stop va a pareggio\n    "rank_on": False,            # classifica delle occasioni: con pochi posti liberi apre prima le migliori\n', "default")
s = once(s, 'for k in ("auto_enabled", "be_after_tp1", "scan_enabled"):', 'for k in ("auto_enabled", "be_after_tp1", "scan_enabled", "rank_on"):', "bool")
i = s.index("async def desk_auto_pass() -> None:\n")
j = s.index("\n\n_desk_auto_last = 0.0", i)
if s.count("async def desk_auto_pass() -> None:") != 1:
    raise SystemExit("STOP: funzione di apertura automatica non trovata. Non tocco nulla.")
s = s[:i] + new_fn.rstrip("\n") + "\n" + s[j:]
d = once(d, '            <Switch value={st.config.be_after_tp1} disabled={busy} onValueChange={(v) => setAuto({ be_after_tp1: v })} testID="desk-be-switch" />\n          </View>\n',
         '            <Switch value={st.config.be_after_tp1} disabled={busy} onValueChange={(v) => setAuto({ be_after_tp1: v })} testID="desk-be-switch" />\n          </View>\n'
         '          <View style={styles.row}>\n            <Text style={styles.line}>Classifica delle occasioni</Text>\n'
         '            <Switch value={!!st.config.rank_on} disabled={busy} onValueChange={(v) => setAuto({ rank_on: v })} testID="desk-rank-switch" />\n          </View>\n'
         '          <Text style={styles.note}>Se ci sono più occasioni che posti liberi, il bot apre prima quelle che promettono più guadagno netto per ogni ora in cui il capitale resta bloccato. Spento = apre le prime che trova.</Text>\n', "ui")
a = once(a, "be_after_tp1: boolean;", "be_after_tp1: boolean; rank_on?: boolean;", "tipo")
os.makedirs("_backups/prima_classifica", exist_ok=True)
for p in (L, S, D, A):
    shutil.copy(p, os.path.join("_backups/prima_classifica", os.path.basename(p)))
for p, t in ((L, l), (S, s), (D, d), (A, a)):
    open(p, "w", encoding="utf-8").write(t)
print("Fatto. Ora git add/commit/push. La classifica parte SPENTA: accendila in Analisi e rischio.")
