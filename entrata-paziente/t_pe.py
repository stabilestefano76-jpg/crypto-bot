import os, sys, asyncio, time
os.environ.update(MONGO_URL="mongodb://x", DB_NAME="t")
sys.path.insert(0, "/tmp/claude-0/pc/sim21/backend")
from mongomock_motor import AsyncMongoMockClient
import server as S
S.db = AsyncMongoMockClient()["t"]
ok=True
def check(n,c):
    global ok; ok&=bool(c); print("OK  " if c else "FAIL", n)
PRICE={"AAAUSDC":100.0}
def c(i,cl,h,l): return [i,0,cl,h,l]
# candele 1h: ribasso con FVG: k-2 minimo 101, k massimo 100.2 -> buco 100.2-101, mid 100.6 sopra il prezzo 100
CS=[c(i,100.5,101.5,100.9) for i in range(30)]
CS+= [c(30,101,101.5,101.0),c(31,100.6,101.0,100.3),c(32,100.1,100.2,99.5),c(33,100,100.4,99.6),c(34,100,100.4,99.6),c(35,100,100.4,99.6)]
async def cand(sym,tf): return CS
async def price(sym): return PRICE[sym]
OPENED=[]
async def open_core(sym, side, lev, rp, force, dc, cfg, auto=False):
    OPENED.append((sym,side)); return {"id":"x","symbol":sym}
S._desk_candles=cand; S._desk_price=price; S._desk_open_core=open_core
async def main():
    cfg=await S.get_config(); dc=await S._desk_cfg()
    check("default spento", dc["limit_entry"] is False)
    await S._desk_auto_try("AAAUSDC","short",dc,cfg); check("spento: apre subito", OPENED==[("AAAUSDC","short")])
    OPENED.clear()
    await S.desk_set_config({"auto_enabled":True,"limit_entry":True}); dc=await S._desk_cfg(); check("si accende", dc["limit_entry"] is True)
    await S._desk_auto_try("AAAUSDC","short",dc,cfg); check("acceso: non apre subito", OPENED==[])
    o=await S.db.desk_pending.find_one({"status":"waiting"}); print(o)
    check("ordine in attesa creato sopra il prezzo", o and o["side"]=="short" and o["level"]>100.0)
    await S._desk_auto_try("AAAUSDC","short",dc,cfg); check("niente doppioni", await S.db.desk_pending.count_documents({})==1)
    await S.desk_pending_pass(); check("prezzo lontano: aspetta", OPENED==[])
    PRICE["AAAUSDC"]=o["level"]+0.01; await S.desk_pending_pass()
    check("livello raggiunto: apre", OPENED==[("AAAUSDC","short")])
    check("ordine segnato eseguito", (await S.db.desk_pending.find_one({"id":o["id"]}))["status"]=="triggered")
    # scadenza
    OPENED.clear(); PRICE["AAAUSDC"]=100.0
    await S.db.desk_pending.insert_one({"id":"e","symbol":"AAAUSDC","side":"short","level":150.0,"price_at":100.0,"created_ts":0,"expires_ts":time.time()-5,"status":"waiting"})
    await S.desk_pending_pass(); check("scaduto: cancellato", (await S.db.desk_pending.find_one({"id":"e"}))["status"]=="cancelled" and OPENED==[])
    # spegnendo la funzione cancella
    await S.db.desk_pending.insert_one({"id":"f","symbol":"AAAUSDC","side":"short","level":150.0,"price_at":100.0,"created_ts":0,"expires_ts":time.time()+999,"status":"waiting"})
    await S.desk_set_config({"limit_entry":False}); await S.desk_pending_pass(); check("spento: ordini cancellati", (await S.db.desk_pending.find_one({"id":"f"}))["status"]=="cancelled")
    st=await S.desk_status() if hasattr(S,"desk_status") else None
    print("ALL OK" if ok else "SOME FAIL")
asyncio.run(main())
