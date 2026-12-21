"""Conform one contiguous RGB48 strip. Run in Blender 4.2."""
import bpy
from pathlib import Path
import sys
run=sys.argv[-1]
assert run.isidentifier()
R=Path(__file__).resolve().parents[1]/'runs'/run
(R/'05_edit').mkdir(exist_ok=True)
folder=R/'04_render/shot_01'
files=[f'poolwall_{i:04}.png' for i in range(1,385)]
assert sorted(p.name for p in folder.iterdir())==files
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.file_preview_type='NONE'
bpy.context.preferences.filepaths.save_version=0
s=bpy.context.scene
s.name='High water | picture master'
s.render.engine='CYCLES'
s.frame_start,s.frame_end,s.render.fps=1,384,24
s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=1920,1080,100
s.view_settings.view_transform='Standard'
s.view_settings.look='None'
s.sequencer_colorspace_settings.name='sRGB'
strip=s.sequence_editor_create().sequences.new_image('01 • High water',str(folder/files[0]),1,1)
for fn in files[1:]:strip.elements.append(fn)
strip.frame_final_duration=len(files)
strip.directory='//../04_render/shot_01/'
strip.use_float=True
strip.colorspace_settings.name='sRGB'
s.render.use_sequencer=True
s.render.filepath='//../rerender/conform_'
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_depth='16'
s.render.image_settings.color_mode='RGB'
for f,label in [(1,'Approach'),(39,'5 m'),(96,'Frontal impact'),(113,'Overtopping'),(176,'Run-up'),(234,'Drawdown'),(312,'Eddies'),(384,'Out')]:
    s.timeline_markers.new(label,frame=f)
for screen in bpy.data.screens:
    if screen.name.startswith('Layout'):
        a=max(screen.areas,key=lambda a:a.width*a.height)
        a.type='SEQUENCE_EDITOR'
        a.spaces.active.view_type='SEQUENCER_PREVIEW'
s.frame_set(176)
for screen in bpy.data.screens:
    for a in screen.areas:
        for space in a.spaces:
            if space.type=='FILE_BROWSER' and space.params:
                # Overwrite any unused bytes of the file browser's previous home path.
                space.params.directory=b'//'+b'_'*250
                space.params.directory=b'//'
bpy.data.orphans_purge(do_recursive=True)
assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(R/'05_edit/BB2695_v3_Edit.blend'),relative_remap=False,compress=True)
print('CONFORM',len(strip.elements),strip.frame_final_end,strip.directory)
