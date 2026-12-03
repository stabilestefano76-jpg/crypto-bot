import desk_logic as dl
cs=[]; p=0.1400
for i in range(40):
    cs.append([i,p,p+0.0008,p-0.0008,p])
cs[-25][3]=0.1500
kw=dict(capital=1000,risk_pct=0.15,leverage=3,fee_pct=0.1,funding_day_pct=0.0,max_leverage=5)
a=dl.risk_plan("short",0.1400,cs,0.0030,**kw)
b=dl.risk_plan("short",0.1400,cs,0.0030,max_stop_atr=4.0,lookback=30,**kw)
for n,x in (("base",a),("struct",b)): print(n,{k:x[k] for k in x if k in("stop","target","notional","size","qty")})
assert b["stop"]>a["stop"]
assert abs(a["stop"]-0.1445)<1e-9
assert abs(b["stop"]-0.1506)<1e-6
# long speculare
c2=[[i,p,p+0.0008,p-0.0008,p] for i in range(40)]; c2[-25][4]=0.1300
l1=dl.risk_plan("long",0.1400,c2,0.0030,**kw); l2=dl.risk_plan("long",0.1400,c2,0.0030,max_stop_atr=4.0,lookback=30,**kw)
assert l2["stop"]<l1["stop"]; print("ok")
