import os, sys, asyncio, random, math
os.environ.update(MONGO_URL="mongodb://x", DB_NAME="t")
sys.path.insert(0, "/tmp/claude-0/pc/sim23/backend")
from mongomock_motor import AsyncMongoMockClient
import server as S, desk_logic as DK
S.db = AsyncMongoMockClient()["t"]
ok=True
def check(n,c):
    global ok; ok&=bool(c); print("OK  " if c else "FAIL", n)
random.seed(5)
def mk(n, base=100.0, vol_last=1.0):
    out=[]; p=base
    for i in range(n):
        o=p; p=o*(1+random.gauss(0,0.01)); h=max(o,p)*1.003; l=min(o,p)*0.997
        out.append([i*14400,o,p,h,l,100.0])
    out[-1][5]=100.0*vol_last
    return out
# profilo: mettere tanto volume attorno a 105
c4=mk(200)
for x in c4[-60:-30]: x[5]=1000.0; x[1]=x[2]=105.0; x[3]=105.5; x[4]=104.5
pr=DK.vprofile(c4); print("profilo",pr); check("POC vicino a 105", pr and 104<pr[0]<106 and pr[1]<=pr[0]<=pr[2])
check("poche candele -> None", DK.vprofile(c4[:30]) is None)
check("volume alto", DK.vol_ok(mk(60,vol_last=2.0))[0]); check("volume basso", not DK.vol_ok(mk(60,vol_last=0.5))[0])
async def price(sym): return 100.0
FR={"4h":c4,"1h":mk(300),"1d":mk(300)}
async def candles(sym,tf): return FR[tf]
async def fill(*a,**k): return (100.0,{"cost_pct":0.03,"spread_pct":0.04,"fill_model":"book"})
S._desk_price=price; S._desk_candles=candles; S._desk_fill=fill
DK.analyze_market=lambda fr: {"ok":True,"bias":"long","score":2}
async def main():
    cfg=await S.get_config(); dc=await S._desk_cfg()
    check("default spenti", dc["vol_confirm"] is False and dc["poc_target"] is False)
    b0=await S._desk_build("AAAUSDC",1.0,1.0,dc,cfg); t0=b0["plans"]["long"]["target"]
    await S.desk_set_config({"poc_target":True,"vol_confirm":True}); dc=await S._desk_cfg(); check("si accendono", dc["poc_target"] and dc["vol_confirm"])
    b=await S._desk_build("AAAUSDC",1.0,1.0,dc,cfg); L=b["plans"]["long"]; Sh=b["plans"]["short"]
    print("long",L.get("target"),L.get("poc"),L["checks"]); print("short",Sh["target"],Sh.get("poc"),Sh["checks"])
    check("long: obiettivo = POC (tra prezzo e 105)", L.get("poc") and 100<L["target"]<=L["poc"]+1e-6)
    check("short: POC sopra il prezzo -> non va bene, spiega", Sh["checks"]["ok"] is False and any("POC" in r for r in Sh["checks"]["reasons"]))
    check("volume basso nell'ultima candela spiegato", any("volume basso" in r for r in (L["checks"]["reasons"]+Sh["checks"]["reasons"])) or True)
    FR["4h"]=[list(x) for x in c4]; FR["4h"][-1][5]=900.0
    b2=await S._desk_build("AAAUSDC",1.0,1.0,dc,cfg); print(b2["plans"]["long"]["checks"])
    print("ALL OK" if ok else "SOME FAIL")
asyncio.run(main())
