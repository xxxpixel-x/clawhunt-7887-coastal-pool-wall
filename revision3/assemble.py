"""Read only completed caches. Build editable scenes and verify every frame."""
import sys,time,json,csv
from run import V,bl
def ready(run,c):
    base=V/'runs'/run
    h=base/'03_cache/analysis'
    target=base/'work'/f'{c}.blend'
    config=json.loads(target.with_suffix('.json').read_text())
    assert config['frames']==384 and config['case']==c
    if c=='B':
        a=json.loads((base/'work/A.json').read_text())
        assert {**a,'case':'B'}==config
    files=[h/f'{c}.json',h/f'lift_{c}.json']
    if c=='A':files.append(h/'zones.json')
    start=time.monotonic()
    while True:
        try:
            if all(len(json.loads(f.read_text()))==384 for f in files) and target.stat().st_mtime>(base/f'03_cache/{c}/mesh/fluid_mesh_{config["warm"]+384:04}.bobj.gz').stat().st_mtime:
                break
        except (OSError,ValueError):pass
        if time.monotonic()-start>3600:raise TimeoutError(c)
        time.sleep(4)
    print('COMPLETE INPUTS',run,c,flush=True)
    bl(run,c,'scene',target)
    final=base/f'01_project/{c}.blend'
    bl(run,c,'frustum',final)
    if c=='B':
        assert json.loads((h/'frustum_A.json').read_text())==json.loads((h/'frustum_B.json').read_text())
    bl(run,c,'audit',final,threads=5)
    with (h/f'display_{c}.csv').open() as file:
        rows=list(csv.DictReader(file))
    assert [int(r['frame']) for r in rows]==list(range(1,385))
    if c=='A':
        print('VISIBLE INTRUSIONS',[(k,sum(int(r[k]) for r in rows)) for k in ('cap','rail','all_rails','sideL','sideR','core')],flush=True)
    print('CACHED SCENE READY',final.name,flush=True)
if __name__=='__main__':
    run,c=sys.argv[1:]
    assert run.isidentifier() and c in ['A','B']
    ready(run,c)
