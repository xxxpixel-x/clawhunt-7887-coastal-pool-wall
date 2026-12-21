"""BB2695 v3. Standard library only, Python 3.11+. Never overwrites a destination."""
import argparse
import hashlib
import json
import re
import shutil
import zipfile
from pathlib import Path, PurePosixPath

HERE=Path(__file__).resolve().parent
REPO='xxxpixel-x/clawhunt-7887-coastal-pool-wall'
TAG='bb2695-v3'
MOVIE='BB2695_v3_16s_24fps.mp4'
LIMIT=2**31
SAMPLES={1,47,183,304,430}

def require(condition,label):
    if not condition:raise ValueError(label)

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def load(p):
    return json.loads(p.read_text(encoding='utf8'))

def index(folder):
    release=load(folder/'release.json')
    require((release['repository'],release['tag'])==(REPO,TAG),'wrong release')
    require(release['master']['name']==MOVIE,'master name')
    names=[x['name'] for x in release['archives']]
    require(names and names==[f'BB2695_v3_{i:02}.zip' for i in range(1,len(names)+1)],'archive sequence')
    require([x['name'] for x in release['support']]==['manifest.json','restore.py'],'support files')
    for item in release['support']:
        p=folder/item['name']
        require(p.stat().st_size==item['bytes'] and sha(p)==item['sha256'],p.name)
    doc=load(folder/'manifest.json')
    require(doc['version']['revision']==TAG and doc['version']['run']=='surge02','wrong manifest')
    require(len(doc['parts'])==len(names),'part count')
    for part,item in zip(doc['parts'],release['archives']):
        require((part['file'],part['size'],part['sha256'],len(part['files']))==
                (item['name'],item['bytes'],item['sha256'],item['files']),item['name'])
    return release,doc

def safe(name):
    p=PurePosixPath(name)
    require(len(p.parts)>1 and p.parts[0]=='revision3' and name==p.as_posix()
        and all(re.fullmatch(r'[a-zA-Z0-9_.-]+',s) and not s.endswith('.') for s in p.parts),name)
    return p

def sampled(name):
    if not re.search(r'/03_cache/[AB]/',name):return True
    return int(re.search(r'_(\d{4})\.',name)[1]) in SAMPLES

def restore(folder,dest,sample):
    meta,doc=index(folder)
    seen=set()
    total=needed=written=files=0
    for part in doc['parts']:
        p=folder/part['file']
        require(0<p.stat().st_size==part['size']<LIMIT and sha(p)==part['sha256'],p.name)
        with zipfile.ZipFile(p) as z:
            require(z.namelist()==list(part['files']),p.name)
            for info in z.infolist():
                k=info.filename
                safe(k)
                require(k.casefold() not in seen and info.file_size>0 and info.compress_type==zipfile.ZIP_STORED,k)
                seen.add(k.casefold())
                total+=info.file_size
                if not sample or sampled(k):needed+=info.file_size
        print('ZIP SHA256',p.name,part['sha256'],flush=True)
    require((len(seen),total)==(meta['file_count'],meta['extracted_bytes']),'totals')
    if dest:
        dest=dest.resolve()
        dest.parent.mkdir(parents=True,exist_ok=True)
        require(shutil.disk_usage(dest.parent).free>needed+11_000_000_000,'insufficient space incl. reserve')
        dest.mkdir(exist_ok=False)
    for part in doc['parts']:
        with zipfile.ZipFile(folder/part['file']) as z:
            for k,expected in part['files'].items():
                with z.open(k) as src:
                    if dest and (not sample or sampled(k)):
                        p=dest/safe(k)
                        require(dest in p.resolve().parents,k)
                        p.parent.mkdir(parents=True,exist_ok=True)
                        with p.open('xb') as out:shutil.copyfileobj(src,out,2**20)
                        actual=sha(p)
                        written+=p.stat().st_size
                        files+=1
                    else:
                        actual=hashlib.file_digest(src,'sha256').hexdigest()
                require(actual==expected,k)
        print('MEMBERS SHA256',part['file'],len(part['files']),flush=True)
    if dest:require(written==needed,'extraction size')
    print(json.dumps(dict(verified=len(seen),bytes=total,restored=files,restored_bytes=written,
        sample_cache=sample,sha256='PASS')))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',nargs='?',type=Path)
    parser.add_argument('--verify-only',action='store_true')
    parser.add_argument('--sample-cache',action='store_true',help='extract only cache frames 1,47,183,304,430 plus all non-cache files')
    opt=parser.parse_args()
    if bool(opt.destination)==opt.verify_only or (opt.verify_only and opt.sample_cache):
        parser.error('specify either a new destination or --verify-only')
    restore(HERE,opt.destination,opt.sample_cache)
