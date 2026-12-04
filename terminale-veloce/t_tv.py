import os, sys, asyncio, math
os.environ.update(MONGO_URL="mongodb://x", DB_NAME="t")
sys.path.insert(0, "/tmp/claude-0/pc/sim_tv_sim22/backend")
from mongomock_motor import AsyncMongoMockClient
import server as S
S.db = AsyncMongoMockClient()["t"]
ok=True
def check(n,c):
    global ok; ok&=bool(c); print("OK  " if c else "FAIL", n)
cs=[]
for i in range(400):
    p=100*(1+0.015*math.sin(i/24*2*math.pi)); cs.append([i,0,p,p*1.002,p*0.998])
async def candles(sym,tf): return cs
async def price(sym): return 100.0
async def lab_get(): return {"rows":[{"n":50}],"at":"x"}
S._desk_candles=candles; S._desk_price=price; S._lab_get=lab_get
S._lab_qualified=lambda res,rig: [{"id":"q1","name":"Strat","tf":"1d","side":"short","t":3.0}]
SIG=[]
S.LAB.live_signals=lambda frames,q,p: list(SIG)
S.LAB.choose=lambda sigs,fee: ((sigs[0],[]) if sigs else (None,["nessun segnale"]))
async def plan(*a,**k): return {"checks":{"ok":True,"reasons":[]}}
S._term_plan=plan
async def main():
    cfg=await S.get_config(); tc=await S._term_cfg() if hasattr(S,"_term_cfg") else {"rigor":"normale"}
    q={"id":"q1","name":"Strat","tf":"1d","family":"f","side":"short","rr":2,"n":50,"coins":5,"net":.3,"gross":.4,"t":3,"win":50,"h1":.1,"h2":.1,"oos":.1,"text":"t"}
    far={"side":-1,"stop":115.0,"target":75.0,"atr":2.0,"q":q}
    near={"side":-1,"stop":101.0,"target":98.5,"atr":0.5,"q":q}
    dc=await S._desk_cfg(); check("default acceso", dc["term_limit"] is True and dc["term_hours"]==48.0)
    SIG[:]=[far]
    r=await S._term_analyze("BTCUSDC",tc,cfg); print(r["verdict"],r["reasons"])
    check("lontano: non entra e spiega", r["verdict"]=="PASSA" and any("troppo lento" in x for x in r["reasons"]))
    SIG[:]=[far,near]
    r=await S._term_analyze("BTCUSDC",tc,cfg); check("sceglie quello vicino", r["verdict"]=="SHORT" and abs(r["target"]-98.5)<1e-9)
    await S.desk_set_config({"term_limit":False}); SIG[:]=[far]
    r=await S._term_analyze("BTCUSDC",tc,cfg); check("spento: come prima", r["verdict"]=="SHORT")
    print("ALL OK" if ok else "SOME FAIL")
asyncio.run(main())
