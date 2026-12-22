import time
from concurrent.futures import ThreadPoolExecutor
from fireline.server import Session
for seed in (72,21,8):
    s=Session(seed)
    while s.right.now<150: s.tick()
    obs=s.right.observe(); p=s.planner; state=(p.name,p.queues,p.planned_at,p.wind,list(p.decisions))
    ref=None
    for n in (0,2,3,4,8):
        p.each = map if n==0 else ThreadPoolExecutor(n).map
        times=[]
        for _ in range(5):
            p.name,p.queues,p.planned_at,p.wind,p.decisions=*state[:4],list(state[4])
            t=time.perf_counter(); p.decide(obs); d=p.explain(); times.append(time.perf_counter()-t)
        same = ref is None or d==ref; ref=ref or d
        print(seed,'threads',n,'decide+explain median',round(sorted(times)[2],3),'same result',same)
