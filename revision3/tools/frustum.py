"""Clip the actual emitter and piston faces to all four shot edges at each active frame."""
from pathlib import Path
import bpy,sys,json,math
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from grid import s,warm,H,case,frames,clock
cam=s.camera
inlet=bpy.data.objects['Fetch | inlet']
board=bpy.data.objects['Piston | normal +Y']
def clip(poly,k,bound,sign):
    out=[]
    for u,v in zip(poly[-1:]+poly[:-1],poly):
        a,b=sign*(u[k]-bound),sign*(v[k]-bound)
        if (a<0)!=(b<0):out.append(u.lerp(v,a/(a-b)))
        if b>=0:out.append(v)
    return out
def top(ob):
    vs=[world_to_camera_view(s,cam,ob.matrix_world@v.co) for v in ob.data.vertices]
    assert min(v.z for v in vs)>cam.data.clip_start
    high=-math.inf
    for f in ob.data.polygons:
        p=clip(clip([vs[j] for j in f.vertices],0,0,1),0,1,-1)
        if p:high=max(high,max(q.y for q in p))
    return round(high*s.render.resolution_y,3)
rows=[]
# Skip cache evaluation for camera-only checks.
bpy.data.objects['Sea_FLIP'].hide_viewport=True
inflow=inlet.modifiers['FLOW'].flow_settings
for i in range(1,clock(frames)+1):
    s.frame_set(i)
    if i<=warm+1:
        pose=[tuple(row) for row in cam.matrix_world]
        if i==1:hold=pose
        assert pose==hold
    rows.append(dict(frame=i-warm,cache=i,active=bool(inflow.use_inflow),source=top(inlet),piston=top(board),camera=[list(row) for row in cam.matrix_world]))
(H/f'frustum_{case}.json').write_text(json.dumps(rows))
live=[r for r in rows if r['active']]
print('CLIPPED',live[0]['cache'],live[-1]['cache'],max(r['source'] for r in live),max(r['piston'] for r in rows),flush=True)
assert max(r['source'] for r in rows)<0 and max(r['piston'] for r in rows)<0
