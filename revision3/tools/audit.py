"""Re-evaluate the geometry nodes and particle lookup in delivery time, including all rails."""
import bpy,sys,json,hashlib,csv,numpy as np
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from grid import R,H,s,case,frames,warm,dom,clock,D
from measure import contact,digest
from retreat import envelopes
rows=json.loads((H/f'{case}.json').read_text())
lift_path=H/f'lift_{case}.json'
lift=json.loads(lift_path.read_text()) if lift_path.exists() else []
subset=[int(x) for x in sys.argv[sys.argv.index('--')+1:]]
assert s.frame_start==clock(1) and s.frame_end==clock(frames)
assert s.render.fps==24 and (s.render.resolution_x,s.render.resolution_y)==(1920,1080)
assert 'Infinity | pool water' not in bpy.data.objects
assert D.cache_frame_start==1 and D.cache_frame_end==clock(frames)
if not subset:
    assert D.has_cache_baked_mesh and D.has_cache_baked_particles and len(rows)==frames
guide=bpy.data.objects.get('Contact | rails and rungs')
def rail_inside(v):
    x,y,z=v.T
    points=v[(z>1.3)&(z<3.73)&(((abs(x-.56)<.36)&(abs(y-1.37)<.42))|
        ((abs(x-4.89)<.4)&(abs(y-3.94)<.36))|((abs(x+4.89)<.4)&(abs(y-8.6)<.36)))]
    hits=np.zeros(len(points),bool)
    for edge in guide.data.edges:
        a,b=(np.asarray(guide.data.vertices[j].co,'f') for j in edge.vertices)
        use=(abs(points-(a+b)*.5)<abs(b-a)*.5+.04).all(1)
        if not use.any():continue
        u=points[use]-a
        d=b-a
        delta=u-np.clip((u@d)/(d@d),0,1)[:,None]*d
        hits[use]|=np.sum(delta**2,axis=1)<.029**2
    if hits.any():print('RAIL',s.frame_current-warm,points[hits][:5],flush=True)
    return int(hits.sum())
retreat=envelopes(rows).mean(0)
def audit(f):
    row=rows[f-1]
    s.frame_set(clock(f))
    assert row['cache']==s.frame_current and row['frame']==f
    ev=dom.evaluated_get(bpy.context.evaluated_depsgraph_get())
    n=len(ev.data.vertices)
    display=np.empty((n,3),'f')
    ev.data.vertices.foreach_get('co',display.ravel())
    native=display.copy()
    if case=='A':
        ev.data.attributes['flipSource'].data.foreach_get('vector',native.ravel())
    density=np.empty(n,'f')
    ev.data.attributes['foamDensity'].data.foreach_get('value',density)
    assert digest(native)==row['mesh_sha256'] and digest(np.rint(density*255).astype('u1'))==row['map_sha256'],f
    if lift:
        ev.data.attributes['runupAir'].data.foreach_get('value',density)
        assert lift[f-1]['vertices']==n and digest(np.rint(density*255).astype('u1'))==lift[f-1]['sha256'],f
    d=np.linalg.norm(display-native,axis=1)
    assert np.isfinite(display).all() and d.max()<.34
    rec=dict(frame=f,cache=clock(f),mesh_ok=1,index_ok=1,display_sha256=digest(display),
        count=n,changed=int((d>1e-5).sum()),max_delta_mm=round(float(d.max())*1000,3))
    if case=='A':
        before=native+np.asarray(ev.matrix_world.translation,'f')
        after=display+np.asarray(ev.matrix_world.translation,'f')
        stats=contact(after)
        rec.update(retreat=round(float(retreat[f-1]),4),all_rails=rail_inside(after))
        for k in ('cap','rail','sideL','sideR','core'):
            rec[k+'_raw']=row[k]
            rec[k]=stats[k]
        x,y,z=before.T
        def p95(tag,mask,raw,shown):
            for name,vals in [('_raw',raw),('',shown)]:
                rec[tag+name]=round(1000*float(np.percentile(vals[mask],95)),3) if mask.any() else ''
        face=(abs(x)<5.45)&(z>=1)&(z<=2.2)&(y>=-.32)&(y<0)
        p95('face_mm',face,-y,-after[:,1])
        top=(abs(x)<5.45)&(y>=.12)&(y<=1.08)&(z>2.642)&(z<=2.96)
        p95('top_mm',top,z-2.642,after[:,2]-2.642)
        for sign in (-1,1):
            side=(x*sign>4.94)&(x*sign<5.96)&(y>1.48)&(y<10.33)&(z>2.742)&(z<3.06)
            p95('side'+str(sign)+'_mm',side,z-2.742,after[:,2]-2.742)
    return rec
out=H/('check_' if subset else ('master_' if 'master_v3' in s else ('finish_' if 'finish' in s else 'display_')))
with out.with_name(out.name+case+('_'+str(subset[0])+'_'+str(subset[-1]) if subset else '')+'.csv').open('w',newline='') as stream:
    w=None
    for i in (subset or range(1,frames+1)):
        r=audit(i)
        if not w:
            w=csv.DictWriter(stream,fieldnames=r.keys())
            w.writeheader()
        w.writerow(r)
        if i%12==0 or i in (1,7,8,15,30,46,97,137,176,234,258,312,384) or subset:
            print('VERIFY',r,flush=True)
            stream.flush()
