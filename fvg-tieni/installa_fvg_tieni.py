#!/usr/bin/env python3
"""Regola del FVG (Analisi e rischio, solo operazioni nuove del desk, NON il Terminale).
All'apertura il bot trova il FVG di riferimento sul grafico a 1 ora (short: il buco lasciato dal ribasso SOPRA il prezzo;
long: il buco lasciato dal rialzo SOTTO il prezzo) e ne segna il 50%.
Quando il prezzo tocca lo stop, il bot guarda l'ultima candela a 1 ora CHIUSA (conta solo la chiusura, non le ombre):
 - chiude oltre il 50% del FVG  -> il movimento continua contro di noi: lo stop scatta;
 - chiude sotto il 50% (short) / sopra (long) -> e' un ritracciamento: l'operazione resta aperta.
Sicurezza: se il prezzo va oltre 1,5 volte la distanza dello stop, chiude comunque. Parte SPENTO. Copie in _backups/prima_fvg_tieni."""
import os, shutil
L = os.path.join("backend", "desk_logic.py"); S = os.path.join("backend", "server.py")
D = os.path.join("frontend", "app", "desk.tsx"); A = os.path.join("frontend", "src", "api.ts")
for p in (L, S, D, A):
    if not os.path.exists(p):
        raise SystemExit("STOP: lancia il comando dalla cartella crypto-bot (manca %s). Non tocco nulla." % p)
l, s, d, a = (open(p, encoding="utf-8").read() for p in (L, S, D, A))
if "fvg_hold" in l:
    raise SystemExit("Gia' installato. Non tocco nulla.")


def once(t, old, new, label):
    if t.count(old) != 1:
        raise SystemExit("STOP: punto da modificare non trovato o duplicato (%s). Non tocco nulla." % label)
    return t.replace(old, new)


l = once(l, '    "max_open": 3,\n', '    "max_open": 3,\n    "fvg_hold": False,           # tiene aperta l\'operazione se il ritracciamento chiude prima del 50% del FVG\n', "default")
l = once(l, "def exit_hit(side: str,", '''def fvg_ref(side: str, candles: list[list[float]], price: float, lookback: int = 40) -> Optional[dict[str, float]]:
    """FVG di riferimento sul grafico a 1 ora (solo candele chiuse; candela = [t, ?, chiusura, massimo, minimo]).
    Short: ultimo buco ribassista (minimo di k-2 sopra massimo di k) che sta sopra il prezzo, con il 50% ancora sopra.
    Long: ultimo buco rialzista sotto il prezzo, con il 50% ancora sotto. None se non c'e'."""
    cs = candles[:-1][-(lookback + 2):]
    for k in range(len(cs) - 1, 1, -1):
        if side == "short":
            lo, hi = cs[k][3], cs[k - 2][4]
            if hi > lo:
                mid = (lo + hi) / 2.0
                if mid > price:
                    return {"lo": lo, "hi": hi, "mid": mid}
        else:
            lo, hi = cs[k - 2][3], cs[k][4]
            if hi > lo:
                mid = (lo + hi) / 2.0
                if mid < price:
                    return {"lo": lo, "hi": hi, "mid": mid}
    return None


def fvg_hold(side: str, mid: float, last_close: float, cur: float, stop: float, fill: float, emergency_r: float = 1.5) -> bool:
    """True = lo stop e' stato toccato ma e' solo un ritracciamento: tieni aperto. Conta la CHIUSURA dell'ultima candela a 1 ora."""
    d = abs(stop - fill)
    if side == "short":
        if cur >= fill + emergency_r * d:
            return False
        return last_close <= mid
    if cur <= fill - emergency_r * d:
        return False
    return last_close >= mid


def exit_hit(side: str,''', "funzioni")
# server.py
for old, new in (('for k in ("auto_enabled", "be_after_tp1", "scan_enabled", "rank_on", "stop_struct"):', 'for k in ("auto_enabled", "be_after_tp1", "scan_enabled", "rank_on", "stop_struct", "fvg_hold"):'),
                 ('for k in ("auto_enabled", "be_after_tp1", "scan_enabled", "stop_struct"):', 'for k in ("auto_enabled", "be_after_tp1", "scan_enabled", "stop_struct", "fvg_hold"):')):
    if s.count(old) == 1:
        s = s.replace(old, new); break
else:
    raise SystemExit("STOP: elenco impostazioni on/off non trovato. Non tocco nulla.")
s = once(s, '''        await db.desk_positions.insert_one(dict(doc))
        await db.desk_wallet.update_one({"_id": "w"}, {"$inc": {"cash": -pl["margin"]}}, upsert=True)
        await _desk_event(symbol, "%s %s %gx a''', '''        if dc.get("fvg_hold") and auto:
            try:
                _fv = DK.fvg_ref(side, await _desk_candles(symbol, "1h"), price)
            except Exception:  # noqa: BLE001
                _fv = None
            if _fv:
                doc["fvg_lo"], doc["fvg_hi"], doc["fvg_mid"] = _fv["lo"], _fv["hi"], _fv["mid"]
        await db.desk_positions.insert_one(dict(doc))
        await db.desk_wallet.update_one({"_id": "w"}, {"$inc": {"cash": -pl["margin"]}}, upsert=True)
        await _desk_event(symbol, "%s %s %gx a''', "apertura")
s = once(s, '''        hit = DK.exit_hit(p["side"], cur, p["stop"], p["target"], p.get("liquidation"))
        if hit:
            await _desk_close(p, cfg, hit, cur)
            continue
        if p.get("tp1")''', '''        hit = DK.exit_hit(p["side"], cur, p["stop"], p["target"], p.get("liquidation"))
        if hit == "stop" and p.get("fvg_mid") and not p.get("tp1_done") and p.get("mng_orig_stop") is None:
            try:
                _c1 = await _desk_candles(p["symbol"], "1h")
                if len(_c1) >= 3 and DK.fvg_hold(p["side"], float(p["fvg_mid"]), float(_c1[-2][2]), cur, float(p["stop"]), float(p["fill_price"])):
                    if not p.get("fvg_held"):
                        await db.desk_positions.update_one({"id": p["id"], "status": "open"}, {"$set": {"fvg_held": True}})
                        await _desk_event(p["symbol"], "STOP toccato ma la candela a 1 ora non ha chiuso oltre il 50%% del FVG (%.6g): e' un ritracciamento, resto aperto (uscita di emergenza oltre 1,5 volte lo stop)." % float(p["fvg_mid"]))
                    hit = None
            except Exception:  # noqa: BLE001
                pass
        if hit:
            await _desk_close(p, cfg, hit, cur)
            continue
        if p.get("tp1")''', "desk_pass")
d = once(d, '          <Text style={styles.note}>Acceso: lo stop va oltre',
         '          <View style={styles.row}>\n            <Text style={styles.line}>Regola del FVG (tiene aperto nei ritracciamenti)</Text>\n'
         '            <Switch value={!!st.config.fvg_hold} disabled={busy} onValueChange={(v) => setAuto({ fvg_hold: v })} testID="desk-fvg-switch" />\n          </View>\n'
         '          <Text style={styles.note}>Acceso: se il prezzo tocca lo stop ma la candela a 1 ora chiude prima del 50% del FVG di riferimento (conta la chiusura, non le ombre), è un ritracciamento e l\'operazione resta aperta. Se chiude oltre il 50% lo stop scatta. Sicurezza: oltre 1,5 volte la distanza dello stop chiude comunque. Vale per le nuove operazioni del bot.</Text>\n'
         '          <Text style={styles.note}>Acceso: lo stop va oltre', "ui") if False else once(d, "          {autoField(\"Stop strutturale: distanza massima",
         '          <View style={styles.row}>\n            <Text style={styles.line}>Regola del FVG (tiene aperto nei ritracciamenti)</Text>\n'
         '            <Switch value={!!st.config.fvg_hold} disabled={busy} onValueChange={(v) => setAuto({ fvg_hold: v })} testID="desk-fvg-switch" />\n          </View>\n'
         '          <Text style={styles.note}>Se il prezzo tocca lo stop ma la candela a 1 ora chiude prima del 50% del FVG di riferimento (conta la chiusura, non le ombre), è un ritracciamento e l\'operazione resta aperta. Se chiude oltre il 50% lo stop scatta. Sicurezza: oltre 1,5 volte la distanza dello stop chiude comunque. Vale per le nuove operazioni del bot.</Text>\n'
         '          {autoField("Stop strutturale: distanza massima', "ui")
a = once(a, "stop_struct?: boolean;", "stop_struct?: boolean; fvg_hold?: boolean;", "tipo")
os.makedirs("_backups/prima_fvg_tieni", exist_ok=True)
for p in (L, S, D, A):
    shutil.copy(p, os.path.join("_backups/prima_fvg_tieni", os.path.basename(p)))
for p, t in ((L, l), (S, s), (D, d), (A, a)):
    open(p, "w", encoding="utf-8").write(t)
print("Fatto. Ora git add/commit/push. La regola del FVG parte SPENTA: accendila in Analisi e rischio.")
