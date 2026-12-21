"""Local revision-three output. Resume with the same command after any interruption."""
from pathlib import Path
import csv,sys,json,subprocess,shutil,time,hashlib,os
from run import V,bl,env
cfg=json.loads((V/'VERSION.json').read_text())
run=cfg['run']
assert cfg['revision']=='bb2695-v3' and run.isidentifier() and cfg['frames']==384 and cfg['warm']==46
R=V/'runs'/run
H=R/'03_cache/analysis'
W=R/'work'
def status(message):
    print(time.ctime(),message,flush=True)
    tmp=V/'work/state.tmp'
    tmp.write_text(json.dumps(dict(stage=message,updated=time.strftime('%Y-%m-%d %H:%M:%S'),pid=os.getpid(),
        run=run,revision=cfg['revision']),indent=2,ensure_ascii=False),'utf8')
    tmp.replace(V/'work/state.json')
def check_space(gb):
    free=shutil.disk_usage(R).free/1e9
    print('FREE GB',round(free,2),flush=True)
    if free<gb:raise RuntimeError('Insufficient local free space')
def run_tool(file,*params):
    subprocess.run([sys.executable,'-B',V/'tools'/file,*params],check=True,env=env)
def audited(case):
    path=H/('master_A.csv' if case=='A' else 'display_B.csv')
    with path.open() as f:rows=list(csv.DictReader(f))
    assert len(rows)==384
    for i,r in enumerate(rows,1):
        assert (int(r['frame']),int(r['cache']))==(i,46+i)
        assert r['index_ok']==r['mesh_ok']=='1'
        if case=='A':
            assert not any(int(r[k]) for k in ('cap','all_rails','sideL','sideR','core')),r
    return rows
def preflight():
    check_space(14)
    for case in 'AB':
        audited(case)
        for kind,name,ext in [('data','data','vdb'),('particles','particles','vdb'),('mesh','mesh','bobj.gz')]:
            for i in range(1,431):
                assert (R/f'03_cache/{case}/{kind}/fluid_{name}_{i:04}.{ext}').stat().st_size>0
        for key in ('foam','lift'):
            assert all((R/f'02_assets/{case}/{key}_{i:04}.png').stat().st_size>0 for i in range(1,385))
    run_tool('score.py',run)
def render(c):
    scene=R/'01_project'/('A_master.blend' if c=='A' else 'B.blend')
    stamp=hashlib.sha256(scene.read_bytes()).hexdigest()
    marker=W/f'production_{c}.json'
    params=dict(scene=scene.name,sha256=stamp,configuration=cfg)
    if marker.exists():assert json.loads(marker.read_text())==params
    else:marker.write_text(json.dumps(params,indent=2))
    folder=R/'04_render/shot_01' if c=='A' else W/'control'
    check_space(10)
    # Each completed frame is renamed atomically. The renderer skips intact RGB48 frames.
    bl(run,c,'render',scene,['main'],threads=10)
    assert all((folder/f'poolwall_{i:04}.png').is_file() for i in range(1,385))
def main():
    preflight()
    if 'check' in sys.argv:return
    status('渲染有墙 A 组 1080p 序列')
    render('A')
    status('套底剪辑工程，比较 A 组编码')
    bl(run,'A','edit',None,[run])
    run_tool('encode.py','master')
    status('渲染无墙 B 组 1080p 序列')
    render('B')
    status('生成同帧连续对照')
    run_tool('encode.py','pair')
    if 'parts' in sys.argv:
        status('核对可用空间并写入本地分卷')
        subprocess.run([sys.executable,'-B',V/'local_parts.py','build'],check=True,env=env)
    status('本地制作任务结束')
if __name__=='__main__':
    try:main()
    except Exception as e:
        if 'check' not in sys.argv:status('制作暂停，检查日志 '+str(e))
        raise
