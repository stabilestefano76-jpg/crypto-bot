#!/usr/bin/env python3
"""Entrata paziente (Analisi e rischio, solo aperture AUTOMATICHE del bot).
Acceso: invece di entrare subito, il bot mette un ORDINE IN ATTESA sul 50% del FVG di riferimento (il livello dove di solito il prezzo ritraccia).
Quando il prezzo ci arriva, il bot apre con tutti i controlli normali (rischio, limiti, direzione scelta, filtro del giorno).
Se il prezzo non ci arriva entro 12 ore, l'ordine viene cancellato. Se non c'e' un FVG chiaro entro 3 ATR dal prezzo, non apre.
Per la sicurezza resta lo stop (attivando anche 'Stop strutturale' e 'Regola del FVG' e' lontano e conta solo la chiusura). Parte SPENTO.
Copie in _backups/prima_entrata_paziente."""
import os, shutil
L = os.path.join("backend", "desk_logic.py"); S = os.path.join("backend", "server.py")
D = os.path.join("frontend", "app", "desk.tsx"); A = os.path.join("frontend", "src", "api.ts")
for p in (L, S, D, A):
    if not os.path.exists(p):
        raise SystemExit("STOP: lancia il comando dalla cartella crypto-bot (manca %s). Non tocco nulla." % p)
l, s, d, a = (open(p, encoding="utf-8").read() for p in (L, S, D, A))
if "limit_entry" in l:
    raise SystemExit("Gia' installato. Non tocco nulla.")
if "def fvg_ref" not in l:
    raise SystemExit("STOP: prima installa il pacchetto fvg-tieni. Non tocco nulla.")


def once(t, old, new, label):
    if t.count(old) != 1:
        raise SystemExit("STOP: punto da modificare non trovato o duplicato (%s). Non tocco nulla." % label)
    return t.replace(old, new)


l = once(l, '    "max_open": 3,\n', '    "max_open": 3,\n    "limit_entry": False,        # entrata paziente: ordine in attesa sul 50% del FVG invece di entrare subito\n', "default")
for old, new in (('"stop_struct", "fvg_hold"):', '"stop_struct", "fvg_hold", "limit_entry"):'),):
    s = once(s, old, new, "on/off")
# 1) _desk_auto_try diventa "subito"; il nuovo _desk_auto_try decide se mettere l'ordine in attesa
s = once(s, "async def _desk_auto_try(sym: str, bias: str, dc: dict[str, Any], cfg: Config) -> Optional[dict[str, Any]]:\n    try:",
'''PEND_HOURS = 12.0
PEND_MAX_ATR = 3.0


async def _desk_auto_try(sym: str, bias: str, dc: dict[str, Any], cfg: Config) -> Optional[dict[str, Any]]:
    """Con l'entrata paziente accesa: ordine in attesa sul 50% del FVG. Altrimenti apre subito come prima."""
    if not dc.get("limit_entry"):
        return await _desk_auto_now(sym, bias, dc, cfg)
    if await db.desk_pending.find_one({"symbol": sym, "status": "waiting"}, {"_id": 1}):
        return None
    cs = await _desk_candles(sym, "1h")
    price = await _desk_price(sym)
    a1 = DK.atr(cs) if cs else None
    fv = DK.fvg_ref(bias, cs, price) if (cs and price and a1) else None
    if not fv or abs(fv["mid"] - price) > PEND_MAX_ATR * a1 or abs(fv["mid"] - price) < 0.2 * a1:
        key = "pend|" + sym
        st = await db.desk_state.find_one({"_id": key}) or {}
        if time.time() - float(st.get("ts", 0)) > 3600:
            await db.desk_state.update_one({"_id": key}, {"$set": {"ts": time.time()}}, upsert=True)
            await _desk_event(sym, "Entrata paziente: %s indicato ma non c'e' un FVG chiaro vicino da aspettare, non metto ordini." % bias)
        return None
    now = time.time()
    await db.desk_pending.insert_one({"id": str(uuid.uuid4()), "symbol": sym, "side": bias, "level": float(fv["mid"]), "price_at": float(price),
                                      "created_ts": now, "expires_ts": now + PEND_HOURS * 3600, "status": "waiting",
                                      "created_at": datetime.now(timezone.utc).isoformat()})
    await _desk_event(sym, "ORDINE IN ATTESA %s: aspetto il prezzo a %.6g (50%% del FVG), ora e' %.6g. Scade tra %d ore." % (bias, fv["mid"], price, int(PEND_HOURS)))
    return None


async def desk_pending_pass() -> None:
    """Controlla gli ordini in attesa: scaduti -> cancella; livello raggiunto -> apre con tutti i controlli."""
    dc = await _desk_cfg()
    items = await db.desk_pending.find({"status": "waiting"}, {"_id": 0}).to_list(50)
    if not items:
        return
    cfg = await get_config()
    for o in items:
        why = None
        if not dc.get("auto_enabled") or not dc.get("limit_entry"):
            why = "funzione spenta"
        elif time.time() > float(o["expires_ts"]):
            why = "scaduto senza arrivare al livello"
        if why:
            await db.desk_pending.update_one({"id": o["id"], "status": "waiting"}, {"$set": {"status": "cancelled", "why": why}})
            await _desk_event(o["symbol"], "Ordine in attesa %s cancellato: %s." % (o["side"], why))
            continue
        cur = await _desk_price(o["symbol"])
        if cur is None:
            continue
        reached = cur >= o["level"] if o["side"] == "short" else cur <= o["level"]
        if not reached:
            continue
        r = await db.desk_pending.update_one({"id": o["id"], "status": "waiting"}, {"$set": {"status": "triggered", "triggered_at": datetime.now(timezone.utc).isoformat()}})
        if not r.modified_count:
            continue
        if await db.desk_positions.find_one({"symbol": o["symbol"], "status": "open"}, {"_id": 1}):
            continue
        await _desk_event(o["symbol"], "Livello raggiunto (%.6g): provo ad aprire %s." % (o["level"], o["side"]))
        await _desk_auto_now(o["symbol"], o["side"], dc, cfg)


@api.post("/desk/pending/cancel/{oid}")
async def desk_pending_cancel(oid: str) -> dict[str, Any]:
    r = await db.desk_pending.update_one({"id": oid, "status": "waiting"}, {"$set": {"status": "cancelled", "why": "annullato da te"}})
    return {"ok": bool(r.modified_count)}


async def _desk_auto_now(sym: str, bias: str, dc: dict[str, Any], cfg: Config) -> Optional[dict[str, Any]]:
    try:''', "auto_try")
s = once(s, "            await desk_pass()\n            _dcl = await _desk_cfg()", "            await desk_pass()\n            await desk_pending_pass()\n            _dcl = await _desk_cfg()", "loop")
# stato
s = once(s, '"open": o_out, "closed": closed, "events": events, "trades": len(allc),',
         '"open": o_out, "closed": closed, "events": events, "trades": len(allc),\n            "pending": await db.desk_pending.find({"status": "waiting"}, {"_id": 0}).to_list(20),', "stato")
a = once(a, "open: DeskRow[]; closed: DeskRow[];\n  events: { at: string; symbol: string; text: string }[]; trades: number; wins: number; realized: number;",
         "open: DeskRow[]; closed: DeskRow[];\n  events: { at: string; symbol: string; text: string }[]; trades: number; wins: number; realized: number;\n  pending?: { id: string; symbol: string; side: string; level: number; price_at: number; expires_ts: number }[];", "tipo stato")
a = once(a, "  close: (id: string) => req<{ ok: boolean }>(\"/desk/close/\" + id, { method: \"POST\" }),",
         "  close: (id: string) => req<{ ok: boolean }>(\"/desk/close/\" + id, { method: \"POST\" }),\n  cancelPending: (id: string) => req<{ ok: boolean }>(\"/desk/pending/cancel/\" + id, { method: \"POST\" }),", "api")
a = once(a, "stop_struct?: boolean;", "stop_struct?: boolean; limit_entry?: boolean;", "tipo cfg")
d = once(d, "        <Text style={[styles.big, { marginTop: spacing.md }]}>Posizioni aperte</Text>",
'''        {!!st.pending && st.pending.length > 0 && (
          <View style={styles.card}>
            <Text style={styles.big}>Ordini in attesa</Text>
            {st.pending.map((o) => (
              <View key={o.id} style={styles.row}>
                <Text style={styles.line}>{o.symbol.replace("USDC", "")} {o.side.toUpperCase()} · aspetto {o.level} (ora {o.price_at}) · scade tra {Math.max(0, Math.round((o.expires_ts - Date.now() / 1000) / 3600))} h</Text>
                <Pressable disabled={busy} onPress={async () => { try { await deskApi.cancelPending(o.id); } catch (e: any) { setMsg("ERRORE: " + String(e?.message ?? e)); } load(); }}><Text style={styles.line}>Annulla</Text></Pressable>
              </View>
            ))}
          </View>
        )}
        <Text style={[styles.big, { marginTop: spacing.md }]}>Posizioni aperte</Text>''', "ui lista")
d = once(d, "          {autoField(\"Stop strutturale: distanza massima",
         '          <View style={styles.row}>\n            <Text style={styles.line}>Entrata paziente (aspetta il FVG)</Text>\n'
         '            <Switch value={!!st.config.limit_entry} disabled={busy} onValueChange={(v) => setAuto({ limit_entry: v })} testID="desk-limit-switch" />\n          </View>\n'
         '          <Text style={styles.note}>Acceso: il bot non entra subito ma mette un ordine in attesa sul 50% del FVG di riferimento. Se il prezzo ci arriva entro 12 ore apre (con tutti i controlli), altrimenti l\'ordine si cancella. Se non c\'è un FVG chiaro vicino, non apre.</Text>\n'
         '          {autoField("Stop strutturale: distanza massima', "ui switch")
os.makedirs("_backups/prima_entrata_paziente", exist_ok=True)
for p in (L, S, D, A):
    shutil.copy(p, os.path.join("_backups/prima_entrata_paziente", os.path.basename(p)))
for p, t in ((L, l), (S, s), (D, d), (A, a)):
    open(p, "w", encoding="utf-8").write(t)
print("Fatto. Ora git add/commit/push. L'entrata paziente parte SPENTA: accendila in Analisi e rischio.")
