"""Re-evaluate the preview at source resolution. These numbers are not master bitrates."""
from pathlib import Path
import sys,subprocess,json
import numpy as np
from PIL import Image
assert sys.argv[1].isidentifier()
base=Path(__file__).resolve().parents[1]/'runs'/sys.argv[1]
folder=base/'work/screen/A'
dest=base/'preview'
n=int(sys.argv[2])
assert n in (192,384)
files=[folder/f'poolwall_{f:04}.png' for f in range(1,n+1)]
assert all(f.is_file() for f in files)
cmd=['ffmpeg','-threads','4','-nostdin','-hide_banner','-y','-v','error','-xerror']
seq=['-framerate','24','-start_number','1','-i',str(folder/'poolwall_%04d.png')]
scale='scale=960:540:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p'
def run(crf,preset):
    tag=f'V3_A_{n}f_540p_crf{crf}'
    mp4=dest/(tag+'.mp4')
    subprocess.run(cmd+seq+['-vf',scale,'-frames:v',str(n),'-an','-c:v','libx264','-preset',preset,'-threads','6','-crf',str(crf),
        '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(mp4)],check=True)
    spec=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_entries','stream=codec_name,nb_read_frames,width,height,avg_frame_rate,duration,bit_rate,pix_fmt','-of','json',str(mp4)]))['streams'][0]
    assert (int(spec['nb_read_frames']),spec['width'],spec['height'],float(spec['duration']),spec['avg_frame_rate'])==(n,960,540,n/24,'24/1')
    subprocess.run(cmd+['-i',str(mp4),*seq,'-filter_complex',f'[1:v]{scale},trim=end_frame={n}[ref];[0:v][ref]libvmaf=shortest=1:log_fmt=json:log_path={tag}_vmaf.json:n_threads=4','-frames:v',str(n),'-f','null','-'],cwd=dest,check=True)
    vmaf=json.loads((dest/(tag+'_vmaf.json')).read_text())
    assert len(vmaf['frames'])==n
    proc=subprocess.Popen(cmd+['-i',str(mp4),'-pix_fmt','rgb24','-f','rawvideo','-'],stdout=subprocess.PIPE)
    delta=[]
    for f in files:
        rgb=np.frombuffer(proc.stdout.read(960*540*3),'u1').reshape(540,960,3)
        with Image.open(f) as image:
            delta.append(round(float(abs(rgb-np.array(image.convert('RGB'),'i2')).mean()),5))
    assert not proc.stdout.read() and not proc.wait()
    stat=dict(video=mp4.name,stream=spec,bytes=mp4.stat().st_size,vmaf=vmaf['pooled_metrics']['vmaf'],mae_max=max(delta))
    print(stat,flush=True)
    stat['rgb_mae']=delta
    return stat
result=[]
for crf,preset in [(15,'medium'),(18,'slow')]:
    result.append(run(crf,preset))
    (dest/f'preview_rate_{n}.json').write_text(json.dumps(result,indent=2))
