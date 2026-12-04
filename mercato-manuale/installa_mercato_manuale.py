#!/usr/bin/env python3
"""Bottone 'Il mercato oggi' (Cruscotto, sotto Gestione): scegli Automatico / Rialzista / Ribassista.
Rialzista = il bot apre solo LONG. Ribassista = il bot apre solo SHORT. Automatico = come prima.
Vale per le aperture automatiche del bot (non per le tue aperture a mano, non per le posizioni gia' aperte).
Parte su Automatico. Copie in _backups/prima_mercato_manuale."""
import os, shutil
S = os.path.join("backend", "server.py"); C = os.path.join("frontend", "app", "cruscotto.tsx"); A = os.path.join("frontend", "src", "api.ts")
for p in (S, C, A):
    if not os.path.exists(p):
        raise SystemExit("STOP: lancia il comando dalla cartella crypto-bot (manca %s). Non tocco nulla." % p)
s, c, a = (open(p, encoding="utf-8").read() for p in (S, C, A))
if '"bias": "auto"' in s:
    raise SystemExit("Gia' installato. Non tocco nulla.")


def once(t, old, new, label):
    if t.count(old) != 1:
        raise SystemExit("STOP: punto da modificare non trovato o duplicato (%s). Non tocco nulla." % label)
    return t.replace(old, new)


s = once(s, '"regime_exit": True, "exit_min_r": 0.0}', '"regime_exit": True, "exit_min_r": 0.0, "bias": "auto"}', "default")
s = once(s, '''    if "regime" in body:
        new["regime"] = bool(body["regime"])
''', '''    if "bias" in body:
        if body["bias"] not in ("auto", "long", "short"):
            raise HTTPException(status_code=400, detail="Scelta non valida.")
        new["bias"] = body["bias"]
    if "regime" in body:
        new["regime"] = bool(body["regime"])
''', "post")
s = once(s, '''    mc = await mng_cfg()
    if not mc.get("regime"):
        return []
    rg = await regime_read()''', '''    mc = await mng_cfg()
    _b = mc.get("bias")
    if _b in ("long", "short") and side != _b:
        return ["hai scelto mercato %s: il bot apre solo %s" % ("rialzista" if _b == "long" else "ribassista", _b)]
    if not mc.get("regime"):
        return []
    rg = await regime_read()''', "blocco")
c = once(c, '''                <Text style={[st.txt, { marginTop: 10, fontWeight: "700" }]}>Filtro del giorno</Text>''',
'''                <Text style={[st.txt, { marginTop: 10, fontWeight: "700" }]}>Il mercato oggi (lo scegli tu)</Text>
                <Text style={[st.dim, { marginBottom: 6 }]}>Rialzista: il bot apre solo long. Ribassista: il bot apre solo short. Automatico: decide da solo. Vale per le nuove aperture del bot; le posizioni già aperte e le tue aperture a mano non cambiano.</Text>
                <View style={{ flexDirection: "row", flexWrap: "wrap" }}>
                  {[{ k: "auto", t: "Automatico" }, { k: "long", t: "Rialzista (solo long)" }, { k: "short", t: "Ribassista (solo short)" }].map((o) => (
                    <Pressable key={o.k} onPress={() => saveMng({ bias: o.k } as any, o.k === "auto" ? "Il bot sceglie da solo." : o.k === "long" ? "Il bot apre solo long." : "Il bot apre solo short.")} style={[st.chip, ((mg.config as any).bias ?? "auto") === o.k && { backgroundColor: WARN }]}>
                      <Text style={[st.txt, { fontWeight: "700", color: ((mg.config as any).bias ?? "auto") === o.k ? "#000" : TXT }]}>{o.t}</Text>
                    </Pressable>
                  ))}
                </View>
                <Text style={[st.txt, { marginTop: 10, fontWeight: "700" }]}>Filtro del giorno</Text>''', "ui")
a = once(a, "regime_exit: boolean; exit_min_r: number };", "regime_exit: boolean; exit_min_r: number; bias?: \"auto\" | \"long\" | \"short\" };", "tipo")
os.makedirs("_backups/prima_mercato_manuale", exist_ok=True)
for p in (S, C, A):
    shutil.copy(p, os.path.join("_backups/prima_mercato_manuale", os.path.basename(p)))
for p, t in ((S, s), (C, c), (A, a)):
    open(p, "w", encoding="utf-8").write(t)
print("Fatto. Ora git add/commit/push.")
