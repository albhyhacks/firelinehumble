"""Instrument the unchanged wind integration test from the outside."""
import asyncio,json,time
from pathlib import Path
import pytest
from fireline import server
from fireline.planner import Planner
spans=[]
def wrap(cls,name):
    old=getattr(cls,name)
    if asyncio.iscoroutinefunction(old):
        async def called(self,*args,**kwargs):
            begin=time.perf_counter()
            try:return await old(self,*args,**kwargs)
            finally:spans.append({'part':cls.__name__+'.'+name,'ms':round((time.perf_counter()-begin)*1000,2)})
    else:
        def called(self,*args,**kwargs):
            begin=time.perf_counter()
            try:return old(self,*args,**kwargs)
            finally:spans.append({'part':cls.__name__+'.'+name,'ms':round((time.perf_counter()-begin)*1000,2)})
    setattr(cls,name,called)
for cls,name in [(server.Session,'wind'),(server.Session,'think'),(server.Session,'state'),(server.Session,'side'),(server.Hub,'change'),(server.Hub,'_publish'),(Planner,'decide')]:wrap(cls,name)
original=server.risk
def risk(*args,**kwargs):
    begin=time.perf_counter()
    try:return original(*args,**kwargs)
    finally:spans.append({'part':'server.risk','ms':round((time.perf_counter()-begin)*1000,2)})
server.risk=risk
run_forever=asyncio.BaseEventLoop.run_forever
def active_loop(loop):
    def wake():loop.call_later(.005,wake)
    wake();return run_forever(loop)
asyncio.BaseEventLoop.run_forever=active_loop
try:code=pytest.main(['-q','-s','tests/test_server.py::test_wind_change_while_playing_gives_a_new_plan_within_3_seconds'])
finally:Path(__file__).with_name('wind_spans.json').write_text(json.dumps(spans,indent=2)+'\n')
raise SystemExit(code)
