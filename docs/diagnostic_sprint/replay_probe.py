"""Repeat the saved demo without changing source or configuration."""
import hashlib,json
from pathlib import Path
from fireline.demo import play,OUT
saved=json.loads(OUT.read_text())['own_wind']
for i in range(2):
 result=play()
 path=Path(__file__).with_name(f'demo_replay_{i}.json')
 path.write_text(json.dumps(result,indent=2)+'\n')
 print(i,{'nearest':result['nearest_ha'],'fireline':result['fireline_ha'],'contained':result['fireline_contained_at'],
 'saved_fireline':saved['fireline_ha'],'saved_contained':saved['fireline_contained_at'],
 'calls':[(x['minute'],x['call']) for x in result['calls']],
 'sha256':hashlib.sha256(path.read_bytes()).hexdigest()},flush=True)
