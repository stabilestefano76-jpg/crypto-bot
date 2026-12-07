#!/usr/bin/env python3
"""Conferma del rifiuto sul FVG (interruttore, di partenza SPENTO). Richiede l'entrata paziente (pacchetto 'entrata-paziente').
Con l'interruttore acceso, l'ordine in attesa sul 50% del FVG non apre piu' appena il prezzo lo tocca: aspetta le candele a 1 ora.
Short: una candela tocca il 50% ma chiude sotto; la candela successiva deve essere rossa e chiudere sotto -> apre.
Se una candela chiude oltre il 50% -> ordine annullato. Long: al contrario. Copie in _backups/prima_fvg_rifiuto."""
import os, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
L = os.path.join("backend", "desk_logic.py"); S = os.path.join("backend", "server.py"); A = os.path.join("frontend", "src", "api.ts"); D = os.path.join("frontend", "app", "desk.tsx")
for p in (L, S, A, D):
    if not os.path.exists(p):
        raise SystemExit("STOP: lancia il comando dalla cartella crypto-bot (manca %s). Non tocco nulla." % p)
l, s, a, d = (open(p, encoding="utf-8").read() for p in (L, S, A, D))
if "def fvg_reject" in l:
    raise SystemExit("Gia' installato. Non tocco nulla.")
if "desk_pending_pass" not in s:
    raise SystemExit("STOP: prima serve il pacchetto 'entrata paziente'. Non tocco nulla.")
LE = '    "limit_entry": False,'
BK = 'for k in ("auto_enabled", '
OLD_R = '        reached = cur >= o["level"] if o["side"] == "short" else cur <= o["level"]\n        if not reached:\n            continue\n'
TY = "stop_struct?: boolean;"
UIS = ['          <View style={styles.row}>\n            <Text style={styles.line}>Obiettivo realistico (non oltre il movimento tipico)</Text>',
       '          {autoField("Lotti (1-3)", "lots")}\n',
       '          <Pressable style={[styles.btn, { opacity: busy || !af ? 0.4 : 1 }]} disabled={busy || !af} onPress={saveAutoNums}>']
UI = next((u for u in UIS if d.count(u) == 1), UIS[0])
for name, t, an in (("limiti", l, LE), ("interruttori", s, BK), ("attesa", s, OLD_R), ("tipi", a, TY), ("pagina", d, UI)):
    if t.count(an) != 1:
        raise SystemExit("STOP: punto di aggancio '%s' non trovato esattamente una volta. Non tocco nulla." % name)
fn = open(os.path.join(HERE, "fvg_reject.py.txt"), encoding="utf-8").read()
NEW_R = '''        if dc.get("fvg_reject"):
            try:
                _c1 = await _desk_candles(o["symbol"], "1h")
                _v, _why, _stage = DK.fvg_reject(o["side"], float(o["level"]), _c1, float(o["created_ts"]))
            except Exception:  # noqa: BLE001
                continue
            if _v == "wait":
                if _stage == "prova" and o.get("rej_stage") != "prova":
                    await db.desk_pending.update_one({"id": o["id"], "status": "waiting"}, {"$set": {"rej_stage": "prova"}})
                    await _desk_event(o["symbol"], "Ordine %s: %s." % (o["side"], _why))
                continue
            if _v == "cancel":
                await db.desk_pending.update_one({"id": o["id"], "status": "waiting"}, {"$set": {"status": "cancelled", "why": _why}})
                await _desk_event(o["symbol"], "Ordine in attesa %s cancellato: %s." % (o["side"], _why))
                continue
            await _desk_event(o["symbol"], "Ordine %s: %s." % (o["side"], _why))
        else:
            reached = cur >= o["level"] if o["side"] == "short" else cur <= o["level"]
            if not reached:
                continue
'''
l = l.replace(LE, '    "fvg_reject": False,       # conferma del rifiuto sul FVG: dopo il tocco del 50% aspetta la candela di conferma a 1 ora\n' + LE)
l = l.rstrip("\n") + "\n" + fn
s = s.replace(BK, BK + '"fvg_reject", ').replace(OLD_R, NEW_R)
a = a.replace(TY, TY + " fvg_reject?: boolean;")
NEW_UI = '''          <View style={styles.row}>
            <Text style={styles.line}>Conferma del rifiuto sul FVG</Text>
            <Switch value={!!st.config.fvg_reject} disabled={busy} onValueChange={(v) => setAuto({ fvg_reject: v })} testID="desk-reject-switch" />
          </View>
          <Text style={styles.note}>Serve l'entrata paziente accesa. Acceso: quando il prezzo tocca il 50% del FVG il bot NON apre subito. Short: se la candela a 1 ora tocca il 50% ma chiude sotto, aspetta la candela dopo: se è rossa e chiude sotto, apre. Se una candela chiude sopra il 50%, annulla (il prezzo non è stato rifiutato). Long: tutto al contrario (serve una candela verde). Se in 3 ore non arriva la conferma, annulla.</Text>
'''
d = d.replace(UI, NEW_UI + UI)
os.makedirs("_backups/prima_fvg_rifiuto", exist_ok=True)
for p in (L, S, A, D):
    shutil.copy(p, os.path.join("_backups/prima_fvg_rifiuto", os.path.basename(p) + ".bak"))
for p, t in ((L, l), (S, s), (A, a), (D, d)):
    open(p, "w", encoding="utf-8").write(t)
print("Fatto. Ora git add/commit/push, poi accendi 'Conferma del rifiuto sul FVG' in Analisi e rischio.")
