"""Density-independent run-up history. Native bobj mesh sampled before display."""
from pathlib import Path
import gzip,numpy as np,time,sys,json
def analyze(base):
    h=base/'03_cache/analysis'
    grid=json.loads((h/'grid_A.json').read_text())
    span=np.array(grid['span'])
    origin=np.array(grid['origin'])
    warm=grid['warm']
    rows=[]
    for f in range(1,grid['delivery']+1):
        start=time.monotonic()
        while not (base/f'02_assets/A/foam_{f:04}.png').is_file():
            if time.monotonic()-start>300:raise TimeoutError(f)
            time.sleep(1)
        with gzip.open(base/f'03_cache/A/mesh/fluid_mesh_{f+warm:04}.bobj.gz') as s:
            count=int.from_bytes(s.read(4),'little')
            v=np.frombuffer(s.read(count*12),'f').reshape(count,3)
        x,y,z=(v*span.max()+(origin+span/2)).T
        # Local high water in three 4 m bays. In each bay quantify raised mesh area
        # per metre of front using the actual sampling pitch. Excludes the filled basin.
        area=(grid['cell'][0]/json.loads((base/'work/A.json').read_text())['mesh'])**2
        raised=(z>2.86)&(y>-1.55)&(y<.66)
        activity=[round(float(np.count_nonzero(raised&(x>=l)&(x<l+4))*area),5) for l in (-6,-2,2)]
        # Sample the upper pool surface per horizontal bin; ignore submerged sides.
        cover=(abs(x)<4.54)&(y>1.8)&(y<10.05)&(z>1.7)
        q=np.full((46,42),np.nan)
        np.fmax.at(q,(((x[cover]+4.54)/.2).astype(int),((y[cover]-1.8)/.2).astype(int)),z[cover])
        rec=dict(frame=f,bays=activity,basin_valid=int(np.isfinite(q).sum()),
                 basin_top_quantiles=np.nanpercentile(q,[5,50,95,99]).round(4).tolist(),
                 area_above_3m=round(float((q>3).sum())*.04,3))
        rows.append(rec)
        if f%12==0 or f in (1,7,8,137,176,234,258,288,312,336,360,384):
            print(rec,flush=True)
            tmp=h/'zones.tmp'
            tmp.write_text(json.dumps(rows))
            tmp.replace(h/'zones.json')
if __name__=='__main__':
    assert sys.argv[1].isidentifier()
    analyze(Path(__file__).resolve().parents[1]/'runs'/sys.argv[1])
