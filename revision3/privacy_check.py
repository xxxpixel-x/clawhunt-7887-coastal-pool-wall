"""Local, read-only byte screen. Supply paths from the actual build workstation.
Blender files are always decoded via zstd, including concatenated frames.
"""
import hashlib, io, json, os, shutil, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

V=Path(__file__).resolve().parent
HOME=Path.home()
WORKSPACE=V.parent
BLENDER=WORKSPACE/'runtime/blender-4.2.23-windows-x64/blender.exe'
TABLE=bytes(range(256)).lower().replace(b'\\',b'/')
def patterns():
    values=[HOME.name,os.environ.get('USERNAME',HOME.name),HOME,WORKSPACE,BLENDER.parent,BLENDER]
    for name in ('BLENDER','BLENDER40'):
        if os.environ.get(name):values.append(Path(os.environ[name]).parent)
    if shutil.which('blender'):values.append(Path(shutil.which('blender')).parent)
    candidates=set()
    for path in values:
        s=str(path).replace('\\','/')
        for v in (s,s.replace('/','//'),s.replace(' ','%20'),s.replace('/','//').replace(' ','%20')):
            for enc in ('utf8','utf-16-le'):
                candidates.add(v.encode(enc).translate(TABLE))
    # A username match also catches the whole home. The workspace covers its runtime.
    return sorted(t for t in candidates if not any(q!=t and q in t for q in candidates))
TOKENS=patterns()
OVERLAP=max(map(len,TOKENS))-1
def screen(data,name):
    normalized=data.translate(TABLE)
    if any(t in normalized for t in TOKENS):
        raise ValueError('workstation identifier in '+name)

def inspect(stream,name,out=None):
    screen(name.encode(),name)
    h=hashlib.sha256()
    raw=0
    prev=b''
    blend=name.lower().endswith('.blend')
    if blend:
        data=stream.read()
        if data[:4]!=b'\x28\xb5\x2f\xfd':raise ValueError('not zstd '+name)
        h.update(data)
        if out:out.write(data)
        expanded=subprocess.run(['zstd','-q','-dc'],input=data,stdout=subprocess.PIPE,check=True).stdout
        if not expanded.startswith(b'BLENDER'):raise ValueError(name)
        stream=io.BytesIO(expanded)
    while data:=stream.read(2**21):
        if not blend:
            h.update(data)
            if out:out.write(data)
        raw+=len(data)
        screen(prev+data,name)
        prev=data[-OVERLAP:]
    if not raw:raise ValueError(name)
    return h.hexdigest(),raw

def check(p):
    key=p.relative_to(V.parent).as_posix()
    with p.open('rb') as stream:sha,size=inspect(stream,key)
    return key,dict(sha256=sha,screened=size,zstd=p.suffix=='.blend')

def scan(files,log):
    with ProcessPoolExecutor(4) as pool:
        rows={}
        for key,result in pool.map(check,files,chunksize=4):
            rows[key]=result
            if len(rows)%250==0:print('SCAN',len(rows),flush=True)
    summary=dict(files=len(rows),zstd=sum(x['zstd'] for x in rows.values()),
        bytes_screened=sum(x['screened'] for x in rows.values()),hits=0)
    log.write_text(json.dumps(dict(summary=summary,files=rows),indent=2),encoding='utf8')
    print('PASS',summary,flush=True)
    return rows

if __name__=='__main__':
    from local_parts import files
    D=V/'local_check/evidence'
    D.mkdir(exist_ok=True,parents=True)
    scan(sorted(files()),D/'source_scan.json')
