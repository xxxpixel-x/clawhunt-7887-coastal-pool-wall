"""Independent tank generation. blender -b --factory-startup -P solve.py -- A (or B)"""
import bpy, time, sys, json, math, bmesh
from pathlib import Path
import argparse, shutil
parser=argparse.ArgumentParser()
parser.add_argument('run')
parser.add_argument('case', choices=['A','B'])
for name,default in [('warm',56),('frames',158),('res',160),('mesh',2)]:
    parser.add_argument('--'+name, type=int, default=default)
for name,default in [('front',-13.),('level',2.43),('speed',8.55),('duration',38),('radius',1.65),('amplitude',2.67),('scale',.256)]:
    parser.add_argument('--'+name, type=float, default=default)
parser.add_argument('--bubbles',action='store_true')
parser.add_argument('--grid-y',type=float,default=0.)
a=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
assert a.run.isidentifier() and 1<=a.frames<=384 and a.warm>=0 and -14.25<=a.front<=-12.5
R=Path(__file__).resolve().parents[1]/'runs'/a.run
case=a.case
last=a.frames+a.warm
assert bpy.app.version[:3]==(4,2,23) and bpy.app.build_options.fluid
assert shutil.disk_usage(R.parents[1]).free > (30 if a.frames==384 else 12)*10**9
cache=R/'03_cache'/case
cache.mkdir(parents=True,exist_ok=False)
temp=R/'work'
temp.mkdir(exist_ok=True)
for sub in ('01_project','02_assets','03_cache/analysis','preview'):
    (R/sub).mkdir(exist_ok=True)
shift=a.front+7.87
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
s=bpy.context.scene
s.frame_start,s.frame_end,s.render.fps=1,last,24
s.unit_settings.system='METRIC'
def group(name):
    col=bpy.data.collections.new(name)
    s.collection.children.link(col)
    return col
drivers=group("01 | Breaker • offshore")
wall=group("02 | PoolWall collision")
def create(name,col,vs,fs,typ):
    m=bpy.data.meshes.new(name)
    m.from_pydata(vs,[],fs)
    bm=bmesh.new()
    bm.from_mesh(m)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges) and bm.calc_volume(signed=True)>0
    bm.to_mesh(m)
    bm.free()
    m.update()
    ob=bpy.data.objects.new(name,m)
    col.objects.link(ob)
    ob.display_type='WIRE'
    ob.hide_render=True
    mod=ob.modifiers.new(typ,'FLUID')
    mod.fluid_type=typ
    return ob,getattr(mod,typ.lower()+'_settings')
def loft(name,col,bands,typ):
    vs=sum(bands,[])
    n=len(bands[0])
    fs=[tuple(range(n)),tuple(range(len(vs)-n,len(vs)))]
    for i in range(0,len(vs)-n,n):
        for j in range(n):
            a=i+j
            b=i+(j+1)%n
            fs.append((a,b,b+n,a+n))
    return create(name,col,vs,fs,typ)
def box(name,pt,span,typ):
    ob,settings=loft(name,drivers,[[(x*span[0]/2,y*span[1]/2,z*span[2]/2) for x,y in
              ((-1,-1),(1,-1),(1,1),(-1,1))] for z in (-1,1)],typ)
    ob.location=pt
    return ob,settings
_,f=box('Still level | Z0',(-3.0,-2,-1.4),(26.6,32.6,2.8),'FLOW')
f.flow_type='LIQUID'
f.flow_behavior='GEOMETRY'
f.surface_distance=0.
p,e=box('Piston | normal +Y',(-3.0,-10.75,0),(26.6,1.02,5.8),'EFFECTOR')
e.subframes=2
for frame,y in [(1,-10.75),(8,-10.75),(46,-9.97),(86,-8.48),(213,-9.24),(324,-9.55),(440,-9.55)]:
    p.location.y=y+shift
    p.keyframe_insert(data_path='location',index=1,frame=frame)
# Localised offshore pulse, all velocities normal to the facade.
bands=[]
for i in range(31):
    x=-9+i*.60
    h=.05+a.amplitude*math.exp(-((x-.12)/3.92)**4)+.22*math.cos(2.35*x)+.105*math.sin(4*x)
    bands.append([(x,a.front-1.67,-1.18),(x,a.front,-1.18),(x,a.front,h),(x,a.front-1.67,h)])
_,f=loft('Fetch | inlet',drivers,bands,'FLOW')
f.flow_type='LIQUID'
f.flow_behavior='INFLOW'
f.surface_distance=0
f.use_initial_velocity=True
f.velocity_coord=(0,a.speed,0)
for frame,state in [(1,False),(8,True),(8+int(a.duration),False)]:
    f.use_inflow=state
    f.keyframe_insert(data_path='use_inflow',frame=frame)
# Continuous seaward retaining wall including the projecting stone coping.
bands=[]
for i in range(25):
    x=-6+.5*i
    toe=.59+.19*math.cos(2.3*x)+.1*math.sin(3.7*x)
    shelf=.12+.125*math.sin(2.6*x)
    bands.append([(x,-toe,-2.85),(x,-toe,-.29),(x,-.40*toe,shelf),(x,0,shelf+.08),
                  (x,0,2.422),(x,-.112,2.422),(x,-.112,2.64),(x,1.456,2.64),
                  (x,1.456,-2.85)])
proxy,e=loft('PoolWall_Effector',wall,bands,'EFFECTOR')
e.surface_distance=.15
e.use_effector=case=='A'
def solid(name,x0,x1,y0,y1,z0,z1,pad=.1):
    ob,eff=loft(name,wall,[[(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)] for z in (z0,z1)],'EFFECTOR')
    eff.surface_distance=pad
    eff.use_effector=case=='A'
solid('Basin slab',-6,6,1.39,10.5,-2.85,1.212)
solid('Back rim',-6,6,10.35,12.1,-2.85,2.742)
for sign in (-1,1):
    solid('Side rim',*sorted((sign*4.903,sign*6)),1.39,10.48,-2.85,2.742)
for j in range(4):
    solid('Stair',4.594-.305*j,4.93,1.44,3.475,1.16,2.2965-.304*j)
# Coarse submerged legs and above-water returns. Sub-cell tube clearance is resolved on display.
for x,y,sx,sy in [(.56,1.368,0,-1),(4.89,3.94,1,0),(-4.89,8.6,-1,0)]:
    for off in (-.29,.29):
        cx,cy=x-off*sy,y+off*sx
        for i,lo in [(-.32,1.36),(.32,2.62)]:
            u,v=cx+i*sx,cy+i*sy
            solid('Ladder leg',u-.065,u+.065,v-.065,v+.065,lo,3.39,.04)
        rings=[]
        for j in range(9):
            theta=j*math.pi/8
            rings.append([(cx+r*math.cos(theta)*sx-w*sy,cy+r*math.cos(theta)*sy+w*sx,3.36+r*math.sin(theta)) for r,w in ((.255,-.065),(.385,-.065),(.385,.065),(.255,.065))])
        _,eff=loft('Ladder crown',wall,rings,'EFFECTOR')
        eff.surface_distance=.04
        eff.use_effector=case=='A'
if case=='A':
    _,pool=box('Basin fill | common FLIP',(0,5.9,(1.18+a.level)/2),(9.82,8.94,a.level-1.18),'FLOW')
    pool.flow_type='LIQUID'
    pool.flow_behavior='GEOMETRY'
    pool.surface_distance=0.
# Permanent promontory, fixed in both solves. The wall fits into its seaward recess.
coast=group("00 | Mainland collision")
outline=[(12,-.15),(9.8,-.15),(8.25,.46),(7.1,.26),(5.99,.46),
         (5.99,12.08),(-5.48,12.08),(-5.86,13.05),(-5.2,14.25),(1.35,15.6),(12,15.6)]
shore,land=loft('Coast | fixed bedrock',coast,[[(x,y,z) for x,y in outline] for z in (-2.9,2.74)],'EFFECTOR')
land.effector_type='COLLISION'
land.surface_distance=.14
land.use_effector=True
dom,d=box('Sea_FLIP',(-3.0,-2+a.grid_y,3.0),(26.,32.,10.8),'DOMAIN')
dom.hide_render=False
dom.display_type='TEXTURED'
d.domain_type='LIQUID'
d.resolution_max=a.res
d.simulation_method='FLIP'
d.flip_ratio=.965
d.time_scale=a.scale
d.timesteps_min=1
d.timesteps_max=6
d.cfl_condition=1.55
d.use_fractions=False
d.delete_in_obstacle=True
d.use_collision_border_top=False
d.use_mesh=True
d.mesh_scale=a.mesh
d.mesh_particle_radius=a.radius
d.use_speed_vectors=True
# Blender 4.2.23 toggles particle systems even on redundant writes.
for key,wanted in [('use_spray_particles',True),('use_foam_particles',True),('use_bubble_particles',a.bubbles)]:
    if getattr(d,key)!=wanted:setattr(d,key,wanted)
    assert getattr(d,key)==wanted
d.sndparticle_potential_min_wavecrest=.96
d.sndparticle_potential_max_wavecrest=4.
d.sndparticle_potential_min_trappedair=2.4
d.sndparticle_potential_max_trappedair=12.
d.sndparticle_potential_min_energy=.94
d.sndparticle_potential_max_energy=4.
d.sndparticle_sampling_wavecrest=57
d.sndparticle_sampling_trappedair=15
d.sndparticle_life_min=3.8
d.sndparticle_life_max=9.4
d.cache_type='ALL'
d.cache_resumable=True
d.cache_data_format='OPENVDB'
d.cache_frame_start=1
d.cache_frame_end=last
d.cache_directory='//../03_cache/'+case
for face in dom.data.polygons:face.use_smooth=True
for ps in dom.particle_systems:
    ps.seed=2695
    ps.settings.render_type='NONE'
bpy.context.view_layer.objects.active=dom
dom.select_set(True)
s.frame_set(1)
s['warm']=a.warm
s['delivery_frames']=a.frames
s['case']=case
s['atlas_side']=2048
s['v3_run']=a.run
s['params']=json.dumps(vars(a),sort_keys=True)
(temp/(case+'.json')).write_text(s['params'])
print(s['params'],flush=True)
path=str(temp/(case+'.blend'))
def save_solver():
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type=='FILE_BROWSER' and space.params:
                    space.params.directory=b'//'+b'_'*250
                    space.params.directory=b'//'
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=path,relative_remap=False,compress=True)
save_solver()
assert Path(bpy.path.abspath(d.cache_directory)).resolve()==cache
print('BEGIN',case,bpy.app.version_string,d.cache_directory,d.resolution_max,d.mesh_scale,d.use_fractions,e.use_effector,flush=True)
start=time.time()
assert 'FINISHED' in bpy.ops.fluid.bake_all()
print('DONE',case,time.time()-start,d.has_cache_baked_data,d.has_cache_baked_mesh,d.has_cache_baked_particles,d.cache_frame_pause_data,flush=True)
assert d.has_cache_baked_data and d.has_cache_baked_mesh and d.has_cache_baked_particles and d.cache_frame_pause_data==last
save_solver()
