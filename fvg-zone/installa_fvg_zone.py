#!/usr/bin/env python3
"""Due interruttori nuovi in 'Analisi e rischio' (di partenza SPENTI), per operare come sul tuo esempio:
 - 'FVG principale': l'ordine in attesa usa il FVG piu' grande e non ancora toccato, invece del piu' vicino;
 - 'Obiettivo sulla prossima zona': l'obiettivo sta sul prossimo supporto (short) o resistenza (long): FVG opposto non riempito o minimo/massimo di swing,
   solo se da' tra 1,5 e 4 volte il rischio; altrimenti resta l'obiettivo di prima.
Richiede 'entrata paziente'. Copie in _backups/prima_fvg_zone."""
import os, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
L = os.path.join("backend", "desk_logic.py"); S = os.path.join("backend", "server.py"); A = os.path.join("frontend", "src", "api.ts"); D = os.path.join("frontend", "app", "desk.tsx")
for p in (L, S, A, D):
    if not os.path.exists(p):
        raise SystemExit("STOP: lancia il comando dalla cartella crypto-bot (manca %s). Non tocco nulla." % p)
l, s, a, d = (open(p, encoding="utf-8").read() for p in (L, S, A, D))
if "def target_zone" in l:
    raise SystemExit("Gia' installato. Non tocco nulla.")
if "desk_pending_pass" not in s or "def vprofile" not in l:
    raise SystemExit("STOP: prima servono i pacchetti 'entrata paziente' e 'volumi e POC'. Non tocco nulla.")
LE = '    "limit_entry": False,'
BK = 'for k in ("auto_enabled", '
VC = '        if dc.get("vol_confirm"):\n'
F1 = 'fv = DK.fvg_ref(bias, cs, price) if (cs and price and a1) else None'
F2 = '_fv = DK.fvg_ref(side, await _desk_candles(symbol, "1h"), price)'
TY = "stop_struct?: boolean;"
UIS = ['          <View style={styles.row}>\n            <Text style={styles.line}>Obiettivo realistico (non oltre il movimento tipico)</Text>',
       '          {autoField("Lotti (1-3)", "lots")}\n',
       '          <Pressable style={[styles.btn, { opacity: busy || !af ? 0.4 : 1 }]} disabled={busy || !af} onPress={saveAutoNums}>']
UI = next((u for u in UIS if d.count(u) == 1), UIS[0])
for name, t, an in (("limiti", l, LE), ("interruttori", s, BK), ("piano", s, VC), ("fvg-attesa", s, F1), ("fvg-apertura", s, F2), ("tipi", a, TY), ("pagina", d, UI)):
    if t.count(an) != 1:
        raise SystemExit("STOP: punto di aggancio '%s' non trovato esattamente una volta. Non tocco nulla." % name)
fn = open(os.path.join(HERE, "zone_funcs.py.txt"), encoding="utf-8").read()
ZB = '''        if dc.get("target_zone") and pl.get("risk_pct_price"):
            _rk = price * pl["risk_pct_price"] / 100.0
            _tz = DK.target_zone(side, frames["1h"], price, _rk, a1)
            if _tz:
                _td = abs(_tz["target"] - price)
                _gf = _td / price
                pl["target"] = _tz["target"]
                pl["gain_pct_price"] = _gf * 100.0
                pl["rr"] = _td / _rk
                pl["expected_gain"] = pl["notional"] * (_gf - pl["cost_pct"] / 100.0)
                pl["zone"] = _tz["why"]
'''
UI_NEW = '''          <View style={styles.row}>
            <Text style={styles.line}>FVG principale (il più grande, non ancora toccato)</Text>
            <Switch value={!!st.config.fvg_main} disabled={busy} onValueChange={(v) => setAuto({ fvg_main: v })} testID="desk-main-switch" />
          </View>
          <Text style={styles.note}>Acceso: l'ordine in attesa usa il FVG più grande delle ultime ore (il cui 50% non è ancora stato toccato) invece del più vicino al prezzo.</Text>
          <View style={styles.row}>
            <Text style={styles.line}>Obiettivo sulla prossima zona</Text>
            <Switch value={!!st.config.target_zone} disabled={busy} onValueChange={(v) => setAuto({ target_zone: v })} testID="desk-zone-switch" />
          </View>
          <Text style={styles.note}>Acceso: l'obiettivo sta sul prossimo supporto (short) o resistenza (long): un FVG opposto non riempito o un minimo/massimo di swing, un po' prima della zona. Vale solo se dà tra 1,5 e 4 volte il rischio; altrimenti resta l'obiettivo di prima.</Text>
'''
l = l.replace(LE, '    "fvg_main": False,         # FVG principale invece del piu\' vicino\n    "target_zone": False,      # obiettivo sulla prossima zona opposta\n' + LE)
l = l.rstrip("\n") + "\n" + fn
s = s.replace(BK, BK + '"fvg_main", "target_zone", ').replace(VC, ZB + VC)
s = s.replace(F1, 'fv = DK.fvg_pick(bias, cs, price, bool(dc.get("fvg_main")), PEND_MAX_ATR * a1, 0.0) if (cs and price and a1) else None')
s = s.replace(F2, '_fv = DK.fvg_pick(side, await _desk_candles(symbol, "1h"), price, bool(dc.get("fvg_main")))')
a = a.replace(TY, TY + " fvg_main?: boolean; target_zone?: boolean;")
d = d.replace(UI, UI_NEW + UI)
os.makedirs("_backups/prima_fvg_zone", exist_ok=True)
for p in (L, S, A, D):
    shutil.copy(p, os.path.join("_backups/prima_fvg_zone", os.path.basename(p) + ".bak"))
for p, t in ((L, l), (S, s), (A, a), (D, d)):
    open(p, "w", encoding="utf-8").write(t)
print("Fatto. Ora git add/commit/push; poi in Analisi e rischio accendi gli interruttori che vuoi.")
