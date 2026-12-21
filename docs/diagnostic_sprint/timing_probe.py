"""Time wind update components without changing behavior or model settings."""
import time,json
from pathlib import Path
from fireline.server import Session
from fireline.world import World
from fireline.planner import Planner
from fireline import ai
stats=[]
def wrap(obj,name):
 original=getattr(obj,name)
 def called(*a,**k):
  start=time.perf_counter();out=original(*a,**k);stats.append([type(obj).__name__+'.'+name,round(time.perf_counter()-start,4)]);return out
 setattr(obj,name,called)
s=Session(21)
while s.right.now<160:s.tick()
for w in [s.left,s.right]:wrap(w,'change_wind')
wrap(s.planner,'decide')
original=ai.predict
def predict(*a,**k):
 start=time.perf_counter();out=original(*a,**k);stats.append(['ai.predict',round(time.perf_counter()-start,4)]);return out
ai.predict=predict
start=time.perf_counter();s.wind((s.state()['wind']['from_deg']+120)%360,8)
stats.append(['Session.wind total',round(time.perf_counter()-start,4)])
Path(__file__).with_name('timing.json').write_text(json.dumps(stats,indent=2)+'\n')
print(stats)
