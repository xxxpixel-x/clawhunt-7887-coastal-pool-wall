"""Build shot and presentation materials on an independent bake."""
import bpy,sys,math,json,random
from mathutils import Vector
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
import surface as sh
from resort import build,mesh,box,place
from grid import R,warm,frames,case,clock
W=R/'work'
c=case
test='draft' in sys.argv
names={k:k+'.blend' for k in 'AB'}
bpy.context.preferences.filepaths.save_version=0
bpy.context.preferences.filepaths.file_preview_type='NONE'
s=bpy.context.scene
s.name='High water | '+c
dom=bpy.data.objects['Sea_FLIP']
d=dom.modifiers['DOMAIN'].domain_settings
if not test:assert d.has_cache_baked_data and d.has_cache_baked_mesh and d.has_cache_baked_particles
d.cache_directory='//../03_cache/'+c
rows=json.loads((R/f'03_cache/analysis/{c}.json').read_text())
assert test or len(rows)==frames
def collection(name):
    g=bpy.data.collections.new(name)
    s.collection.children.link(g)
    bpy.context.view_layer.active_layer_collection=bpy.context.view_layer.layer_collection.children[name]
    return g
def shoot():
    collection('05 | Shot 01')
    bpy.ops.object.armature_add(location=(-2.11,.14,1.56))
    arm=bpy.context.object
    arm.name='CameraRig'
    arm.hide_render=True
    b=arm.pose.bones[0]
    b.name='Centre of action'
    for f,x,z in [(1,0,-.31),(150,.42,1.29),(235,.65,.66),(384,1.08,.12)]:
        b.location=(x,z,0)
        b.keyframe_insert(data_path='location',frame=f+warm)
    bpy.ops.object.camera_add()
    cam=s.camera=bpy.context.object
    cam.name='01 | Drift'
    cam.data.lens=49
    cam.data.clip_end=450
    con=cam.constraints.new('TRACK_TO')
    con.target=arm
    con.subtarget=b.name
    con.track_axis='TRACK_NEGATIVE_Z'
    con.up_axis='UP_Y'
    for f,pt in [(1,(10.49,-18.65,12.32)),(384,(8.65,-15.92,10.65))]:
        cam.location=pt
        cam.keyframe_insert(data_path='location',frame=f+warm)
    for fc in cam.animation_data.action.fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
    world=s.world=bpy.data.worlds.new('Maritime | afternoon')
    world.use_nodes=True
    t=world.node_tree
    sky=sh.node(t,'ShaderNodeTexSky',-540,100)
    sky.sky_type='NISHITA'
    sky.sun_elevation=math.radians(39)
    sky.sun_rotation=math.radians(154)
    sky.sun_disc=False
    sky.dust_density=1.6
    sh.plug(t,t.nodes['Background'],{0:sky.outputs[0],1:.238})
    bpy.ops.object.light_add(type='SUN',location=(-5,-3,10))
    sun=bpy.context.object
    sun.rotation_euler=Vector((1.108,.207,-1)).to_track_quat('-Z','Y').to_euler()
    sun.data.energy=5.65
    sun.data.angle=.069
    sun.data.color=(1,.891,.757)
    s.render.engine='CYCLES'
    s.cycles.samples=64
    s.cycles.use_adaptive_sampling=True
    s.cycles.adaptive_threshold=.04
    s.cycles.adaptive_min_samples=6
    s.cycles.use_denoising=True
    s.cycles.denoiser="OPTIX"
    s.cycles.max_bounces=7
    s.cycles.diffuse_bounces=2
    s.cycles.glossy_bounces=3
    s.cycles.transmission_bounces=5
    s.cycles.caustics_reflective=False
    s.cycles.caustics_refractive=False
    s.cycles.sample_clamp_indirect=4
    s.cycles.seed=2695
    s.cycles.device='GPU'
    s.render.use_persistent_data=True
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=-.32
    s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=1920,1080,100
    im=s.render.image_settings
    im.file_format='PNG'
    im.color_depth='16'
    im.color_mode='RGB'
    im.compression=20
    s.render.filepath='//../rerender/'+c+'/poolwall_'
    for f,name in [(1,'Approach'),(39,'5 m'),(96,'Frontal impact'),(113,'Overtopping'),(176,'Run-up'),(234,'Drawdown'),(312,'Eddies')]:s.timeline_markers.new(name,frame=f+warm)
def marine():
    collection('04 | Tide')
    from shore import cove
    cove()
    floor=sh.stone('Bottom | green schist',(.005,.037,.051),(.024,.137,.142),1.3,.03)
    box('Seabed',floor,(0,0,-2.59),(160,160,.4))
    horizon=sh.water()
    for x,y,w,l in [(-3,74.6,180,126),(-3,-80,180,126),(-51.41,-2.7,76,28.61),(47.11,-2.7,76,28.61)]:
        sheet=mesh('Open water | beyond basin',horizon,[(x+i*w*.5,y+j*l*.5,-.04) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],[(0,1,2,3)])
        sheet.visible_shadow=False
    dom.data.materials.append(sh.water(sea=True))
    sh.index_map(dom,c)
    if c=='A' and 'raw' not in sys.argv:
        import film
        film.add(dom,rows)
    for ps in dom.particle_systems:
        st=ps.settings
        if st.type not in ('SPRAY','FOAM'):continue
        mist=st.type=='SPRAY'
        m,t,b=sh.base(st.type+' | spindrift',(.84,.976,1),.22 if mist else .49)
        sh.plug(t,b,{'Transmission Weight':.22 if mist else .03,'IOR':1.333,'Emission Color':(.62,.84,.92,1),'Emission Strength':.66})
        if mist and c=='A' and 'raw' not in sys.argv:
            from mist import attach
            attach(t,rows)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,location=(0,0,-30))
        grain=place(bpy.context.object,st.type+' | instancer',m)
        if mist:
            # One editable aerosol cluster per native SPRAY sample. No independent motion.
            import bmesh
            from mathutils import Matrix
            bm=bmesh.new()
            bm.from_mesh(grain.data)
            rng=random.Random(634)
            for i in range(11):
                v=Vector((rng.gauss(0,4.5),rng.gauss(0,3.4),rng.gauss(0,6.7)))
                bmesh.ops.create_icosphere(bm,subdivisions=1,radius=rng.uniform(.17,.47),matrix=Matrix.Translation(v))
            bm.to_mesh(grain.data)
            bm.free()
        for p in grain.data.polygons:p.use_smooth=True
        st.instance_object=grain
        st.render_type='OBJECT'
        st.particle_size=.012 if mist else .009
        st.size_random=.81
        st.display_percentage=100
pool=collection('03 | Lido • visible pool module')
build(rows)
pool.hide_render=c=='B'
pool.hide_viewport=c=='B'
marine()
shoot()
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
    if o.hide_render and o.type=='MESH':o.hide_set(True)
s.camera.select_set(True)
bpy.context.view_layer.objects.active=s.camera
s.frame_start=clock(1)
s.frame_end=clock(frames)
s.frame_set(clock(1))
for scr in bpy.data.screens:
    for area in scr.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.region_3d.view_perspective='CAMERA'
            space.overlay.show_overlays=False
            space.shading.color_type='MATERIAL'
for screen in bpy.data.screens:
    for a in screen.areas:
        for space in a.spaces:
            if space.type=='FILE_BROWSER' and space.params:
                # Overwrite any unused bytes of the file browser's previous home path.
                space.params.directory=b'//'+b'_'*250
                space.params.directory=b'//'
bpy.data.orphans_purge(do_recursive=True)
fn=R/'01_project'/(('probe_'+str(len(rows))+'_' if test else '')+names[c])
if 'finish' in sys.argv:
    assert c=='A' and not test
    fn=R/'01_project'/'A_master.blend'
    s['finish']='Lower wash taper 0.08 to 0.50 m, both side coping tops'
    s['master_v3']=True
print('BUILD',c,fn.name,len(s.objects),d.has_cache_baked_mesh,len(rows),flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(fn),compress=True,relative_remap=False)
