import os, sys, asyncio
os.environ.update(MONGO_URL="mongodb://x", DB_NAME="t")
sys.path.insert(0, "/tmp/claude-0/pc/sim22/backend")
from mongomock_motor import AsyncMongoMockClient
import server as S, desk_logic as DK
S.db = AsyncMongoMockClient()["t"]
ok=True
def check(n,c):
    global ok; ok&=bool(c); print("OK  " if c else "FAIL", n)
import math
# prezzo che oscilla +-1.5% con periodo 24h: escursione media misurabile
cs=[]
for i in range(400):
    p=100*(1+0.015*math.sin(i/24*2*math.pi*1.0))
    cs.append([i,0,p,p*1.002,p*0.998])
tm=DK.typical_move("short",cs,24); tl=DK.typical_move("long",cs,24); print(tm,tl)
check("movimento tipico plausibile (1-4%)", 0.01<tm<0.04 and 0.01<tl<0.04)
check("poche candele -> None", DK.typical_move("short",cs[:10],24) is None)
async def main():
    dc=await S._desk_cfg(); check("default spento", dc["real_target"] is False and dc["real_hours"]==24.0)
    await S.desk_set_config({"real_target":True,"real_hours":12}); dc=await S._desk_cfg(); check("si accende e ore salvate", dc["real_target"] is True and dc["real_hours"]==12.0)
    try: await S.desk_set_config({"real_hours":1}); check("ore fuori limite rifiutate", False)
    except Exception: check("ore fuori limite rifiutate", True)
    kw=dict(capital=500,risk_pct=0.3,leverage=3,fee_pct=0.1,funding_day_pct=0.0,max_leverage=5)
    # candele normali per atr; ultimo prezzo 100
    base=S._desk_risk_plan("short",100.0,cs,1.0,**kw)
    real=S._desk_risk_plan("short",100.0,cs,1.0,real_hours=24,**kw)
    print(base["gain_pct_price"],real["gain_pct_price"],real["rr"])
    check("obiettivo accorciato al movimento tipico", real["gain_pct_price"]<base["gain_pct_price"] and abs(real["gain_pct_price"]-tm*100)<1e-6 and real.get("real_target"))
    check("stop invariato", abs(real["stop"]-base["stop"])<1e-9)
    near=S._desk_risk_plan("short",100.0,cs,0.1,real_hours=24,**kw)   # target piu' vicino del tipico: non cambia
    print("ALL OK" if ok else "SOME FAIL")
asyncio.run(main())
