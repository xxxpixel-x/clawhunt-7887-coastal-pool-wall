"""Read-only local production progress. A frame is counted only after the final rename."""
import json,sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
V=Path(__file__).resolve().parent
cfg=json.loads((V/'VERSION.json').read_text())
base=V/'runs'/cfg['run']
state=V/'work/state.json'
if state.exists():
    s=json.loads(state.read_text('utf8'))
    print(s['updated'],s['stage'],'PID',s['pid'])
for c,path in [('A',base/'04_render/shot_01'),('B',base/'work/control')]:
    frames=sorted(path.glob('poolwall_????.png'))
    latest=max(frames,key=lambda p:p.stat().st_mtime) if frames else None
    print(c,len(frames),'/',cfg['frames'],'最近写入',latest.name if latest else '—')
for item in [base/'07_output/BB2695_v3_16s_24fps.mp4',base/'preview/V3_AB_Continuous.mp4',V/'parts'/cfg['revision']/'manifest.json']:
    print('已生成' if item.exists() else '待生成',item.name)
