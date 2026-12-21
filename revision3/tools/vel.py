import bpy,sys,numpy as np,pyopenvdb as vdb
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
import grid as g
s=bpy.context.scene
for f in map(int,sys.argv[sys.argv.index('--')+1:]):
    s.frame_set(s['warm']+f)
    d=bpy.data.objects['Sea_FLIP'].evaluated_get(bpy.context.evaluated_depsgraph_get())
    p=np.empty((len(d.data.vertices),3),'f')
    v=np.empty_like(p)
    d.data.vertices.foreach_get('co',p.ravel())
    x,y,z=(p+np.array(d.matrix_world.translation)).T
    vel=np.zeros((*g.shape,3),'f')
    vdb.read(str(g.R/f'03_cache/{g.case}/data/fluid_data_{g.clock(f):04}.vdb'),'velocity').copyToArray(vel)
    ids=((np.stack([x,y,z],axis=1)-g.origin)/g.dx).astype(int).clip(0,np.array(g.shape)-1)
    v=vel[tuple(ids.T)]
    for tag,m in [('sea',(abs(x)<6)&(y<-2)&(z>-.1)),('front',(abs(x)<6)&(y>-1.5)&(y<1.41)&(z>2.4)),('air',(abs(x)<6)&(y>-1.5)&(y<4.)&(z>3.45))]:
        if m.any():
            print(f,tag,m.sum(),'length',np.percentile(np.linalg.norm(v[m],axis=1),[10,50,90,99]).round(3),'vz',np.percentile(v[m,2],[1,50,95]).round(3))
