"""Configure the active revision 3 Blender process only."""
import bpy
assert bpy.app.version[:3]==(4,2,23)
scene=bpy.context.scene
assert scene['v3_run']=='surge02' and scene['warm']==46
dom=bpy.data.objects['Sea_FLIP']
d=dom.modifiers['DOMAIN'].domain_settings
assert d.has_cache_baked_mesh and d.has_cache_baked_particles
assert scene.frame_start==47 and scene.frame_end==430
p=bpy.context.preferences.addons['cycles'].preferences
try:
    p.compute_device_type='OPTIX'
    p.refresh_devices()
    for device in p.devices:device.use=device.type=='OPTIX'
    scene.cycles.device='GPU' if any(device.use for device in p.devices) else 'CPU'
except (TypeError,RuntimeError):
    scene.cycles.device='CPU'
if scene.cycles.device=='CPU':scene.cycles.denoiser='OPENIMAGEDENOISE'
print('READY V3',scene['case'],scene.cycles.device,scene.frame_current-46,d.cache_directory,flush=True)
