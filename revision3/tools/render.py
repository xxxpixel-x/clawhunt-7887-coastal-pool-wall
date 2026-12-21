"""Render directly from an open file. Optional modes draft, cold and without."""
import bpy,sys,time,struct,hashlib,json,numpy as np
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
import grid as g
from png_metadata import clear
from grid import R,clock
from measure import contact
W=R/'work'
lift_manifest=R/f'03_cache/analysis/lift_{g.case}.json'
lift=json.loads(lift_manifest.read_text()) if lift_manifest.exists() else []
def gpu(s):
    p=bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type='OPTIX'
    if bpy.app.version[:2]==(4,0):p.get_devices_for_type('OPTIX')
    else:p.refresh_devices()
    for dev in p.devices:dev.use=dev.type=='OPTIX'
    devices=[d.name for d in p.devices if d.use]
    assert devices
    print('OPTIX',devices,flush=True)
    s.cycles.device='GPU'
def verify(row,strict=True):
    ev=bpy.data.objects['Sea_FLIP'].evaluated_get(bpy.context.evaluated_depsgraph_get())
    n=len(ev.data.vertices)
    mesh=np.empty((n,3),'f')
    ev.data.vertices.foreach_get('co',mesh.ravel())
    display=None
    if 'flipSource' in ev.data.attributes:
        before=np.empty_like(mesh)
        ev.data.attributes['flipSource'].data.foreach_get('vector',before.ravel())
        delta=np.linalg.norm(mesh-before,axis=1)
        stats=contact(mesh+np.array(ev.matrix_world.translation,'f'))
        assert np.isfinite(mesh).all() and delta.max()<.45
        print('DISPLAY',row['frame'],int((delta>1e-5).sum()),round(float(delta.max()),5),stats,flush=True)
        mesh=before
    density=np.empty(n,'f')
    ev.data.attributes['foamDensity'].data.foreach_get('value',density)
    mesh_ok=hashlib.sha256(mesh.tobytes()).hexdigest()==row['mesh_sha256']
    index_ok=hashlib.sha256(np.rint(255*density).astype('u1').tobytes()).hexdigest()==row['map_sha256']
    if 'runupAir' in ev.data.attributes:
        ev.data.attributes['runupAir'].data.foreach_get('value',density)
        assert hashlib.sha256(np.rint(255*density).astype('u1').tobytes()).hexdigest()==lift[row['frame']-1]['sha256']
    assert n>40000 and (not strict or (mesh_ok and index_ok)),(n,mesh_ok,index_ok,density.max(),row['frame'])
    return dict(vertices=n,mesh=mesh_ok,density=index_ok,**{p.settings.type:len(p.particles) for p in ev.particle_systems})
def main():
    c=g.case
    mode,*frames=sys.argv[sys.argv.index('--')+1:]
    s=bpy.context.scene
    if mode=='cpucheck':
        s.cycles.device='CPU'
        s.cycles.denoiser='OPENIMAGEDENOISE'
        s.render.resolution_percentage=25
        s.cycles.samples=5
    else:gpu(s)
    assert s.name.endswith(c)
    rows=json.loads((R/f'03_cache/analysis/{c}.json').read_text())
    out=W/mode/c
    if mode=='main':
        assert g.D.has_cache_baked_mesh and g.frames==384 and len(rows)==384 and len(lift)==384
        assert c=='B' or 'master_v3' in s
        assert s.cycles.samples==64 and abs(s.cycles.adaptive_threshold-.04)<1e-6
        out=R/'04_render/shot_01' if c=='A' else W/'control'
    if mode=='draft':
        s.render.resolution_percentage=50
        s.cycles.samples=12
    if mode in ('test','screen','clip','drawdown','toe'):
        s.render.resolution_percentage={'test':100,'screen':50,'clip':25,'drawdown':100,'toe':100}[mode]
        s.cycles.samples={'test':24,'screen':12,'clip':6,'drawdown':24,'toe':24}[mode]
        s.cycles.adaptive_threshold=.105
    if mode in ('mist_on','mist_off'):
        s.cycles.samples=24
        s.cycles.adaptive_threshold=.105
        s.render.use_border=s.render.use_crop_to_border=True
        s.render.border_min_x=550.1/1920
        s.render.border_max_x=1550.1/1920
        s.render.border_min_y=250.1/1080
        s.render.border_max_y=690.1/1080
        if mode=='mist_off':
            spray=next(ps.settings for ps in g.dom.particle_systems if ps.settings.type=='SPRAY')
            t=spray.instance_object.data.materials[0].node_tree
            bs=t.nodes['Principled BSDF']
            strength=bs.inputs['Emission Strength']
            t.links.remove(strength.links[0])
            strength.default_value=.66
            t.links.new(bs.outputs[0],t.nodes['Material Output'].inputs['Surface'])
    if mode=='native':
        mod=bpy.data.objects['Sea_FLIP'].modifiers['Thin film | display only']
        mod.show_render=mod.show_viewport=False
        bpy.context.view_layer.update()
    if mode=='without':
        bpy.data.objects['Sea_FLIP'].data.materials[0].node_tree.nodes['Foam • gain'].inputs[1].default_value=0
    out.mkdir(exist_ok=True,parents=True)
    for f in (map(int,frames) if frames else range(1,g.frames+1)):
        while (W/'pause-render').exists():time.sleep(10)
        target=out/f'poolwall_{f:04}.png'
        if mode=='main' and target.exists():
            with target.open('rb') as stream:
                assert struct.unpack('>IIBB',stream.read(26)[16:26])==(1920,1080,16,2)
            continue
        start=time.perf_counter()
        s.frame_set(clock(f))
        assert rows[f-1]['cache']==s.frame_current
        res=verify(rows[f-1],bpy.app.version[:2]==(4,2))
        print('CHECK',c,f,res,flush=True)
        part=target.with_suffix('.part.png')
        s.render.filepath=str(part)
        assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        with part.open('rb') as stream:
            w,h,b,t=struct.unpack('>IIBB',stream.read(26)[16:26])
        size=(1000,440) if s.render.use_border else (1920*s.render.resolution_percentage//100,1080*s.render.resolution_percentage//100)
        assert (w,h,b,t)==(*size,16,2)
        if mode=='main':
            meta=clear(part)
            print('IDAT',f,meta[-1],flush=True)
        part.replace(target)
        print('FRAME',json.dumps(dict(case=c,frame=f,sec=round(time.perf_counter()-start,3),bytes=target.stat().st_size,**res)),flush=True)
if __name__=='__main__':main()
