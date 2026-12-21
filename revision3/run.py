"""Local-only revision 3 job launcher. Python 3.11+ and Blender 4.2.23."""
import os,subprocess,sys,shutil,json,time,argparse
from pathlib import Path
V=Path(__file__).resolve().parent
work=V/'work'
blender=V.parent/'runtime/blender-4.2.23-windows-x64/blender.exe'
env=os.environ.copy()
for key,folder in [('CUDA_CACHE_PATH','cuda'),('OPTIX_CACHE_PATH','optix'),('BLENDER_USER_CONFIG','config'),('BLENDER_USER_RESOURCES','blender')]:
    p=work/folder
    p.mkdir(exist_ok=True,parents=True)
    env[key]=str(p)
env['PYTHONUTF8']='1'
def bl(run,case,tool,scene=None,args=(),threads=6):
    assert run.isidentifier() and case in ('A','B')
    stamp=time.strftime('%H%M%S')+'_'+str(os.getpid())+'_'+str(time.time_ns()%1000000)
    path=work/f'{run}_{tool}_{case}_{stamp}.log'
    cmd=[blender,'-b','--factory-startup','--disable-autoexec','-t',str(threads)]
    if scene:
        assert scene.is_file()
        cmd+=[scene]
    cmd+=['--python-exit-code','11','-P',V/'tools'/(tool+'.py'),'--',*map(str,args)]
    print('START',path.name,*args[:6],flush=True)
    with path.open('wb') as out:
        rc=subprocess.call(cmd,stdout=out,stderr=subprocess.STDOUT,env=env,cwd=V)
    if rc:
        with path.open('rb') as inp:
            inp.seek(max(0,path.stat().st_size-1800))
            print(inp.read().decode(errors='replace'),flush=True)
        raise RuntimeError(path)
    print('DONE',path.name,flush=True)
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('run')
    parser.add_argument('case',choices=['A','B'])
    parser.add_argument('step',choices=['solve','measure','aeration','scene','finish','probe','audit','render','frustum'])
    parser.add_argument('args',nargs=argparse.REMAINDER)
    a=parser.parse_args()
    assert a.run.isidentifier()
    run,c,step=a.run,a.case,a.step
    base=V/'runs'/run
    raw=base/'work'/f'{c}.blend'
    final=base/'01_project'/f'{c}.blend'
    if step=='solve':
        return bl(run,c,step,args=[run,c,*a.args],threads=12)
    if step in ('measure','aeration','scene'):
        return bl(run,c,step,raw)
    if step=='finish':
        assert c=='A'
        bl(run,c,'scene',raw,['finish'])
        final=base/'01_project/A_master.blend'
        bl(run,c,'frustum',final)
        return bl(run,c,'audit',final)
    if step=='probe':
        mode,*frames=a.args
        rows=json.loads((base/f'03_cache/analysis/{c}.json').read_text())
        assert frames and max(map(int,frames))<=len(rows)
        if len(rows)<384:
            bl(run,c,'scene',raw,['draft'])
            final=max(base.glob(f'01_project/probe_*_{c}.blend'),key=lambda f:f.stat().st_mtime)
        else:bl(run,c,'scene',raw)
        bl(run,c,'render',final,[mode,*frames])
        return
    if step=='render' and a.args[0]=='main':
        assert shutil.disk_usage(base).free>12e9
        if c=='A':final=base/'01_project/A_master.blend'
    bl(run,c,step,final,a.args)
if __name__=='__main__':main()
