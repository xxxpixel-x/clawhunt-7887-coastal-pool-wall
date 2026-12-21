"""Measure RGB48 masters and a full-resolution split screen from existing frames."""
import hashlib, json, shutil, struct, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image

V=Path(__file__).resolve().parents[1]
cfg=json.loads((V/'VERSION.json').read_text())
assert __debug__ and cfg['revision']=='bb2695-v3' and cfg['run']=='surge02'
R=V/'runs'/cfg['run']
T=R/'work/encoding'
O=R/'07_output'
A=R/'04_render/shot_01'
B=R/'work/control'
F=384
T.mkdir(exist_ok=True)
O.mkdir(exist_ok=True)
assert cfg['frames']==F and cfg['size']==[1920,1080] and cfg['fps']==24

def dump(path,data):
    path.write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')

def source(folder):
    return ['-framerate','24','-start_number','1','-i',str(folder/'poolwall_%04d.png')]

def check_frames(folder):
    seen=set()
    for i in range(1,F+1):
        path=folder/f'poolwall_{i:04}.png'
        raw=path.read_bytes()
        assert raw[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>IIBB',raw[16:26])==(1920,1080,16,2)
        with Image.open(path) as im:im.verify()
        seen.add(hashlib.sha256(raw).digest())
    assert len(seen)==F

def atoms(path):
    length=path.stat().st_size
    result=[]
    with path.open('rb') as f:
        while f.tell()<length:
            start=f.tell()
            n,key=struct.unpack('>I4s',f.read(8))
            if n==1:n=struct.unpack('>Q',f.read(8))[0]
            if n==0:n=length-start
            assert 8<=n<=length-start
            result.append(key.decode('ascii'))
            f.seek(start+n)
    assert result.index('moov')<result.index('mdat')
    return result

def verify(file,ab=False,report_as=None):
    raw=subprocess.check_output(['ffprobe','-v','error','-count_frames','-count_packets',
        '-show_streams','-show_format','-show_chapters','-of','json',file])
    info=json.loads(raw)
    s,=info['streams']
    fmt=info['format']
    assert not info['chapters'] and float(fmt['duration'])==16 and int(fmt['size'])==file.stat().st_size
    fmt['filename']=(report_as or file).name
    fmt['atoms']=atoms(file)
    expected=dict(width=3840 if ab else 1920,height=1080,codec_name='h264',profile='High',
        level=50 if ab else 41,pix_fmt='yuv420p',color_space='bt709',color_range='tv',
        color_primaries='bt709',color_transfer='bt709',avg_frame_rate='24/1',r_frame_rate='24/1',
        nb_frames=str(F),nb_read_frames=str(F),nb_read_packets=str(F),duration='16.000000',start_time='0.000000')
    for key,value in expected.items():assert s.get(key)==value,(key,s)
    dump(T/((report_as or file).stem+'.ffprobe.json'),info)
    return {**expected,'bit_rate':s['bit_rate'],'faststart':True,'audio':False}

def ff(args):
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-y',*args],cwd=T,check=True)

def convert():
    return ('scale=1920:1080:flags=lanczos:out_color_matrix=bt709:out_range=tv,'
            'setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv,format=yuv420p')

def encode(target,crf,preset,ab=False):
    cmd=source(A)
    if ab:cmd+=source(B)+['-filter_complex',f'[0:v]{convert()}[a];[1:v]{convert()}[b];[a][b]hstack,'
        'setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv']
    else:cmd+=['-vf',convert()]
    pending=target.with_suffix('.partial.mp4')
    print('ENCODE',target.name,flush=True)
    ff(cmd+['-an','-c:v','libx264','-preset',preset,'-crf',str(crf),'-frames:v',str(F),'-pix_fmt','yuv420p',
        '-profile:v','high','-level:v','5.0' if ab else '4.1','-x264-params',
        'ref=4:colorprim=bt709:transfer=bt709:colormatrix=bt709' if ab else 'ref=4',
        '-maxrate','160M' if ab else '60M','-bufsize','200M' if ab else '75M',
        '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',
        '-movflags','+faststart',str(pending)])
    spec=verify(pending,ab,target)
    pending.replace(target)
    return spec

def measure(target,folder,offset=None):
    crop='' if offset is None else f'crop=1920:1080:{offset}:0,'
    name=target.stem+('' if offset is None else '_B' if offset else '_A')
    print('VMAF',name,flush=True)
    ff(['-i',target,*source(folder),'-filter_complex',
        f'[1:v]{convert()}[ref];[0:v]{crop}null[test];[test][ref]libvmaf=log_fmt=json:log_path={name}.json:n_threads=6',
        '-f','null','-'])
    info=json.loads((T/(name+'.json')).read_text())
    assert [x['frameNum'] for x in info['frames']]==list(range(F))
    v=info['pooled_metrics']['vmaf']
    delta=[]
    with subprocess.Popen(['ffmpeg','-nostdin','-v','error','-xerror','-i',target,
            '-vf',crop+'scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24',
            '-f','rawvideo','-'],stdout=subprocess.PIPE) as proc:
        try:
            for i in range(1,F+1):
                frame=np.frombuffer(proc.stdout.read(1920*1080*3),'u1').reshape(1080,1920,3)
                with Image.open(folder/f'poolwall_{i:04d}.png') as pic:
                    ref=np.asarray(pic.convert('RGB'),dtype='i2')
                delta.append(round(float(np.mean(abs(frame-ref))),6))
            assert not proc.stdout.read() and proc.wait()==0
        finally:
            if proc.poll() is None:proc.kill()
    print('RESULT',name,v['mean'],v['min'],max(delta),flush=True)
    return dict(vmaf_mean=v['mean'],vmaf_min=v['min'],vmaf_all=[x['metrics']['vmaf'] for x in info['frames']],
        mae_max=max(delta),mae_max_frame=delta.index(max(delta))+1,mae_all=delta)

def details(target,spec):
    with target.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(name=target.name,spec=spec,bytes=target.stat().st_size,sha256=sha)

def rate(crf,preset):
    target=T/f'v3_crf{crf}_{preset}.mp4'
    return {**details(target,encode(target,crf,preset)),**measure(target,A)}

def main():
    assert shutil.disk_usage(R).free>13e9
    check_frames(A)
    reports=[rate(18,'slow'),rate(15,'medium')]
    dump(T/'comparison.json',reports)
    passing=[r for r in reports if r['mae_max']<=5]
    if not passing:raise RuntimeError('Inspect frame errors before selecting the master')
    best=min(passing,key=lambda r:r['bytes'])
    file=O/'BB2695_v3_16s_24fps.mp4'
    shutil.copyfile(T/best['name'],file)
    assert verify(file)==best['spec'] and details(file,best['spec'])['sha256']==best['sha256']
    dump(O/'selection.json',best)

def pair():
    assert shutil.disk_usage(R).free>13e9
    check_frames(A)
    check_frames(B)
    file=R/'preview/V3_AB_Continuous.mp4'
    report=details(file,encode(file,14,'medium',True))
    report['left_A']=measure(file,A,0)
    report['right_B']=measure(file,B,1920)
    assert max(report[x]['mae_max'] for x in ('left_A','right_B'))<=5
    dump(R/'preview/AB_metrics.json',report)

if __name__=='__main__':
    for arg in sys.argv[1:]:{'master':main,'pair':pair}[arg]()
