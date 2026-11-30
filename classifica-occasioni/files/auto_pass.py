async def rank_hold_h(sym: str) -> float:
    """Ore tipiche in cui un'operazione su questa moneta tiene bloccato il capitale (dalle operazioni chiuse; altrimenti 8 ore)."""
    def med(xs: list[float]) -> float:
        xs = sorted(xs)
        return xs[len(xs) // 2] if len(xs) % 2 else (xs[len(xs) // 2 - 1] + xs[len(xs) // 2]) / 2.0
    docs = await db.desk_positions.find({"status": "closed"}, {"_id": 0, "symbol": 1, "opened_at": 1, "closed_at": 1}).sort("closed_at", -1).to_list(400)
    allh, mine = [], []
    for d in docs:
        h = _crus_hold_h(d.get("opened_at"), d.get("closed_at"))
        if h is None or h <= 0:
            continue
        allh.append(h)
        if d.get("symbol") == sym:
            mine.append(h)
    v = med(mine) if len(mine) >= 3 else med(allh) if len(allh) >= 5 else 8.0
    return max(0.5, min(72.0, float(v)))


async def desk_auto_pass() -> None:
    """Apertura automatica: per ogni moneta, se il mercato indica long/short e TUTTI i controlli passano, apre.
    Con la 'classifica delle occasioni' accesa, quando ci sono piu' occasioni che posti liberi apre prima le migliori:
    punteggio = (guadagno atteso netto / capitale impegnato) / ore in cui il capitale resta bloccato, pesato dalla forza del segnale."""
    dc = await _desk_cfg()
    if not dc["auto_enabled"]:
        return
    cfg = await get_config()
    ranked = bool(dc.get("rank_on"))
    cands: list[dict[str, Any]] = []
    for sym in await _desk_symbols(dc):
        if await db.desk_positions.find_one({"symbol": sym, "status": "open"}, {"_id": 1}):
            continue
        try:
            b = await _desk_build(sym, float(dc["auto_leverage"]), float(dc["auto_risk_pct"]), dc, cfg)
        except HTTPException:
            continue
        bias = b["analysis"]["bias"]
        if bias not in ("long", "short"):
            continue
        if not ranked:
            await _desk_auto_try(sym, bias, dc, cfg)
            continue
        try:
            pl = b["plans"][bias]
            gain, margin = float(pl["expected_gain"]), float(pl["margin"])
        except Exception:  # noqa: BLE001
            gain, margin = 1.0, 1.0
        if gain <= 0 or margin <= 0:
            await _desk_auto_try(sym, bias, dc, cfg)        # lascia che siano i controlli normali a dire perche' non apre
            continue
        cands.append({"sym": sym, "bias": bias, "gain": gain, "margin": margin, "strength": abs(float(b["analysis"].get("score") or 0.0))})
    if not ranked or not cands:
        return
    mx = max(c["strength"] for c in cands) or 1.0
    for c in cands:
        c["hold"] = await rank_hold_h(c["sym"])
        c["score"] = (0.5 + 0.5 * c["strength"] / mx) * (c["gain"] / c["margin"]) / c["hold"] * 100.0     # % del capitale impegnato, per ora
    cands.sort(key=lambda c: c["score"], reverse=True)
    max_open = int(dc["max_open"])
    opened: list[str] = []
    cut: list[dict[str, Any]] = []
    for i, c in enumerate(cands):
        if await db.desk_positions.count_documents({"status": "open"}) >= max_open:
            cut = cands[i:]
            break
        doc = await _desk_auto_try(c["sym"], c["bias"], dc, cfg)
        if doc:
            opened.append(c["sym"])
            await db.desk_positions.update_one({"id": doc["id"]}, {"$set": {"rank_score": round(c["score"], 3), "rank_pos": i + 1, "rank_of": len(cands), "rank_hold_h": round(c["hold"], 2)}})
    if cut and opened:
        sig = ",".join(c["sym"] for c in cands) + "|" + ",".join(opened)
        st = await db.desk_state.find_one({"_id": "rank"}) or {}
        if st.get("sig") != sig or time.time() - float(st.get("ts", 0)) > 1800:
            await db.desk_state.update_one({"_id": "rank"}, {"$set": {"sig": sig, "ts": time.time()}}, upsert=True)
            await _desk_event("CLASSIFICA", "Classifica occasioni (%% di capitale impegnato per ora): %s. Posti pieni: apro prima le migliori (%s), salto %s." % (
                ", ".join("%s %.2f" % (c["sym"].replace("USDC", ""), c["score"]) for c in cands),
                ", ".join(s.replace("USDC", "") for s in opened), ", ".join(c["sym"].replace("USDC", "") for c in cut)))


async def _desk_auto_try(sym: str, bias: str, dc: dict[str, Any], cfg: Config) -> Optional[dict[str, Any]]:
    try:
        return await _desk_open_core(sym, bias, float(dc["auto_leverage"]), float(dc["auto_risk_pct"]), False, dc, cfg, auto=True)
    except HTTPException as e:
        # un solo messaggio per motivo: niente spam ogni minuto
        key = "auto|" + sym
        st = await db.desk_state.find_one({"_id": key}) or {}
        sig = __import__("re").sub(r"\d+(\.\d+)?", "#", str(e.detail))  # i numeri che cambiano non contano
        if st.get("why") != sig or time.time() - float(st.get("ts", 0)) > 3600:
            await db.desk_state.update_one({"_id": key}, {"$set": {"why": sig, "ts": time.time()}}, upsert=True)
            await log_reject(sym, "-", "desk", "controllo ingresso (auto, " + bias + "): " + str(e.detail))
            await _desk_event(sym, "Auto: %s indicato ma non apro - %s" % (bias, e.detail))
        return None
