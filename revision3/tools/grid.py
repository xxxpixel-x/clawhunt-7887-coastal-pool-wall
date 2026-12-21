"""Read the actual unevaluated box, liquid field transform and cache timing."""
import bpy, json, numpy as np, pyopenvdb as vdb
from pathlib import Path
s=bpy.context.scene
R=Path(bpy.data.filepath).resolve().parents[1]
H=R/'03_cache'/'analysis'
dom=bpy.data.objects['Sea_FLIP']
D=dom.modifiers['DOMAIN'].domain_settings
case=s['case']
assert Path(bpy.path.abspath(D.cache_directory)).resolve()==R/'03_cache'/case
box=np.array([tuple(dom.matrix_world@v.co) for v in dom.data.vertices])
origin,end=box.min(0),box.max(0)
span=end-origin
warm=s['warm']
frames=s['delivery_frames']
def clock(f):
    assert 1<=f<=frames
    return warm+f
def field(i):
    return vdb.read(str(R/f'03_cache/{case}/data/fluid_data_{i:04}.vdb'),'phi')
sample=field(1)
shape=tuple(sample.metadata['file_base_resolution'])
dx=np.array(sample.transform.voxelSize())
assert np.allclose(dx,span.max()/D.resolution_max) and np.all(abs(dx*shape-span)<dx*.51)
assert np.allclose(sample.transform.indexToWorld((0,0,0)),0)
side=s['atlas_side']
info=dict(shape=shape,cell=dx.tolist(),origin=origin.tolist(),span=span.tolist(),side=side,
    warm=warm,delivery=frames,systems=[p.settings.type for p in dom.particle_systems],version=bpy.app.version_string)
def phi(i):
    g=field(i)
    assert tuple(g.metadata['file_base_resolution'])==shape and np.allclose(g.transform.voxelSize(),dx)
    a=np.empty(shape,'f')
    g.copyToArray(a)
    return a
def local(z,q):
    i,j=np.floor((q[:,:2]-origin[:2])/dx[:2]).astype(int).T
    return z[i.clip(0,shape[0]-1),j.clip(0,shape[1]-1)]
def heights(a):
    wet=a<0
    top=shape[2]-np.argmax(wet[:,:,::-1],axis=2)
    z=origin[2]+top*dx[2]
    z[~wet.any(axis=2)]=np.nan
    return z
if __name__=='__main__':
    print(json.dumps(info))
    (H/f'grid_{case}.json').write_text(json.dumps(info,indent=2))
