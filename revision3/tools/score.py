"""Compare completed A and B native measurements on their common delivery timeline."""
from pathlib import Path
import json,sys,csv
def stats(base):
    h=base/'03_cache/analysis'
    a,b=[json.loads((h/f'{c}.json').read_text()) for c in 'AB']
    assert len(a)==len(b)==384
    assert all(x['frame']==y['frame']==i and x['cache']==y['cache']==i+46 and x['mesh_sha256']!=y['mesh_sha256'] for i,(x,y) in enumerate(zip(a,b),1))
    assert json.loads((h/'frustum_A.json').read_text())==json.loads((h/'frustum_B.json').read_text())
    def maximum(k,start,end):
        i=max(range(start-1,end),key=lambda i:a[i][k])
        j=max(range(start-1,end),key=lambda i:b[i][k])
        return dict(frame=i+1,A=a[i][k],B_same=b[i][k],B_peak=b[j][k],B_frame=j+1,window=[start,end])
    res=dict(meshes=384,pre_roll=46,camera_matched=True,core_max=max(r['core'] for r in a),
        stations_082=[next(r['frame'] for r in a if (r['stations'][i] or 0)>.82) for i in range(4)],
        cap_95=next(r['frame'] for r in a if r['z95']>2.64),
        first_cross_10=next(r['frame'] for r in a if r['cross']>=10),
        first_pool_10=next(r['frame'] for r in a if r['over_pool_vertices']>=10),
        main={k:maximum(k,88,178) for k in ('z_max','z95','mid_z')},
        spray=maximum('spray_clear',88,198),whole_shot={k:maximum(k,1,384) for k in ('z_max','max_z','spray_clear')})
    for c in 'AB':
        table=h/('master_A.csv' if c=='A' else 'display_B.csv')
        if table.is_file():
            with table.open() as handle:
                data=list(csv.DictReader(handle))
            assert len(data)==384 and all(r['index_ok']==r['mesh_ok']=='1' for r in data)
            if c=='A':
                res['intrusions']={k:dict(maximum=max(int(r[k]) for r in data),frames=[int(r['frame']) for r in data if int(r[k])]) for k in ('cap','rail','all_rails','sideL','sideR','core')}
    with (base/'preview/native_AB.csv').open('w',newline='') as handle:
        w=csv.writer(handle)
        w.writerow(['frame','cache','seconds','A_max_m','B_max_m','A_p95_m','B_p95_m','A_spray_clear','B_spray_clear','A_core','A_pool_p50_m'])
        for x,y in zip(a,b):w.writerow([x['frame'],x['cache'],round((x['frame']-1)/24,5),x['z_max'],y['z_max'],x['z95'],y['z95'],x['spray_clear'],y['spray_clear'],x['core'],x['pool_q'][1]])
    (base/'preview/stats.json').write_text(json.dumps(res,indent=2))
    print(json.dumps(res,indent=2))
if __name__=='__main__':
    assert sys.argv[1].isidentifier()
    stats(Path(__file__).resolve().parents[1]/'runs'/sys.argv[1])
