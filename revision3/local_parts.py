"""Assemble a local release set. No network access. Python 3.11+, zstd."""
import json, shutil, sys, zipfile, hashlib
from pathlib import Path
import privacy_check
from restore import MOVIE, TAG, REPO, LIMIT, sha, load, require, safe, restore

V=Path(__file__).resolve().parent
cfg=load(V/'VERSION.json')
R=V/'runs/surge02'
H=R/'03_cache/analysis'
E=V/'local_check/evidence'
dest=V/'parts'/TAG
master=R/'07_output'/MOVIE
def files():
    for name in ['VERSION.json','run.py','produce.py','assemble.py','local_parts.py','samples.py',
                 'status.py','README.md','privacy_check.py','restore.py']:
        yield V/name
    yield from sorted((V/'tools').glob('*.py'))
    for name in ['DELIVERY.md','VERIFICATION.md','FILE_SCHEDULE.md','RIGHTS_AND_BOM.md','shotlist.csv',
                 'manifest.json','06_audio/README.md','08_preview/V3_A_15.jpg',
                 '08_preview/impact_AB.jpg','08_preview/shot_01.mp4',
                 '01_project/A_master.blend','01_project/B.blend','05_edit/BB2695_v3_Edit.blend',
                 'work/A.json','work/B.json','work/A.blend','work/B.blend','07_output/selection.json',
                 'work/encoding/comparison.json','work/encoding/BB2695_v3_16s_24fps.ffprobe.json',
                 'work/encoding/V3_AB_Continuous.ffprobe.json']:
        yield R/name
    yield master
    for name in ['opening_F001-F046.mp4','V3_A_F001-F192_540p.mp4','V3_A_384f_540p_crf18.mp4',
                 'preview_rate_384.json','spray_counts.json','native_AB.csv','V3_A_15.jpg','keyframes.json',
                 'stats.json','V3_AB_Continuous.mp4','AB_metrics.json','impact_AB.jpg','drawdown.jpg',
                 'opening_compare.jpg','spray_312.jpg']:
        yield R/'preview'/name
    for pattern in ('*.json','*.npz','master_A.csv','display_B.csv'):
        yield from sorted(H.glob(pattern))
    for c in 'AB':
        for kind in ('foam','lift'):
            for i in range(1,385):yield R/f'02_assets/{c}/{kind}_{i:04}.png'
    for i in range(1,385):yield R/f'04_render/shot_01/poolwall_{i:04}.png'
    for c in 'AB':
        for i in range(1,431):
            for sub,stem,ext in [('config','config','uni'),('data','fluid_data','vdb'),
                                 ('mesh','fluid_mesh','bobj.gz'),('particles','fluid_particles','vdb')]:
                yield R/f'03_cache/{c}/{sub}/{stem}_{i:04}.{ext}'

def key(p):return p.relative_to(V.parent).as_posix()

def plan():
    require(cfg['revision']==TAG and cfg['run']=='surge02','version')
    selected=load(R/'07_output/selection.json')
    pair=load(R/'preview/AB_metrics.json')
    for path,report in [(master,selected),(R/'preview/V3_AB_Continuous.mp4',pair)]:
        s=report['spec']
        require(report['sha256']==sha(path) and report['bytes']==path.stat().st_size and
            s['faststart'] and s['nb_read_frames']=='384' and s['color_range']=='tv' and
            all(s['color_'+k]=='bt709' for k in ('space','primaries','transfer')),path.name)
    require(selected['spec']['level']==41 and selected['spec']['profile']=='High','master compatibility')
    for x in (selected,pair['left_A'],pair['right_B']):
        require(len(x['mae_all'])==len(x['vmaf_all'])==384 and max(x['mae_all'])<=5,'frame metrics')
    items=list(files())
    require(len(items)==len(set(items)) and len(items)>5400,'inventory')
    chunks=[[]]
    total=size=0
    for p in items:
        safe(key(p))
        require(p.resolve()==p and p.is_file() and 0<p.stat().st_size<1820000000,key(p))
        if size+p.stat().st_size>1820000000:
            chunks.append([])
            size=0
        chunks[-1].append(p)
        size+=p.stat().st_size
        total+=p.stat().st_size
    print('PLAN',len(items),total,len(chunks),flush=True)
    for i,chunk in enumerate(chunks,1):
        print(i,len(chunk),key(chunk[0]),key(chunk[-1]),flush=True)
    return chunks,total

def asset(p):
    require(0<p.stat().st_size<LIMIT,p.name)
    return dict(name=p.name,bytes=p.stat().st_size,sha256=sha(p))
def save(p,d):
    p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n',encoding='utf8')

def build():
    chunks,total=plan()
    require(not dest.exists() and shutil.disk_usage(V).free>total+12_000_000_000,'space or existing package')
    E.mkdir(exist_ok=True,parents=True)
    rows=privacy_check.scan([p for chunk in chunks for p in chunk],E/'source_scan.json')
    dest.mkdir(parents=True,exist_ok=False)
    records=[]
    archives=[]
    for i,chunk in enumerate(chunks,1):
        require(shutil.disk_usage(V).free>13_000_000_000,'reserve')
        out=dest/f'BB2695_v3_{i:02}.zip'
        record=dict(file=out.name,files={})
        with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_STORED,allowZip64=False) as z:
            for p in chunk:
                name=key(p)
                digest=hashlib.sha256()
                with p.open('rb') as src,z.open(name,'w') as stream:
                    while buf:=src.read(2**21):
                        digest.update(buf)
                        stream.write(buf)
                require(digest.hexdigest()==rows[name]['sha256'],name)
                record['files'][name]=digest.hexdigest()
        info=asset(out)
        record.update(sha256=info['sha256'],size=info['bytes'])
        records.append(record)
        archives.append({**info,'files':len(chunk)})
        print('LOCAL',out.name,info['bytes'],shutil.disk_usage(V).free,flush=True)
    save(dest/'manifest.json',dict(version=cfg,parts=records))
    shutil.copyfile(V/'restore.py',dest/'restore.py')
    shutil.copyfile(master,dest/MOVIE)
    standalone=asset(dest/MOVIE)
    require(standalone['sha256']==rows[key(master)]['sha256'],'master')
    support=[asset(dest/p) for p in ('manifest.json','restore.py')]
    save(dest/'release.json',dict(repository=REPO,tag=TAG,master=standalone,archives=archives,support=support,
        file_count=len(rows),extracted_bytes=total,archive_bytes=sum(a['bytes'] for a in archives)))
    sums=[standalone,*archives,*support,asset(dest/'release.json')]
    (dest/'SHA256SUMS').write_text(''.join(f"{x['sha256']}  {x['name']}\n" for x in sums),encoding='ascii',newline='\n')
    print('BUILT',len(sums)+1,'assets',flush=True)

if __name__=='__main__':
    {'plan':plan,'build':build,'verify':lambda:restore(dest,None,False)}[sys.argv[1]]()
