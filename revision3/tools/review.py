"""Generate the local samples and evidence. All frame numbers here refer to delivery."""
import sys,json,subprocess,csv
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from opening import font
assert sys.argv[1].isidentifier()
R=Path(__file__).resolve().parents[1]/'runs'/sys.argv[1]
H=R/'03_cache/analysis'
V=R/'preview'
W=R/'work'
white='#e5eff1'
amber='#ffd08b'
mint='#8de3cd'
dim='#a6c2c7'
def new(w,h,title,sub):
    board=Image.new('RGB',(w,h),'#0c212b')
    d=ImageDraw.Draw(board)
    d.text((30,22),title,font=font(32,True),fill=white)
    d.text((w-30,45),sub,font=font(18),anchor='rm',fill=dim)
    return board,d
def frame(folder,c,f,w):
    with Image.open(W/folder/c/f'poolwall_{f:04}.png') as im:
        return im.convert('RGB').resize((w,w*9//16),Image.Resampling.LANCZOS)
def read(c):
    return json.loads((H/f'{c}.json').read_text())
def compare():
    left,right=read('A'),read('B')
    lens=[json.loads((H/f'frustum_{c}.json').read_text()) for c in 'AB']
    assert lens[0]==lens[1] and len(lens[0])==430
    board,d=new(1516,1480,'涌潮    /    第三版同帧对照','迎浪区最高点    ·    海平面为 0 米    /    24 fps')
    for j,(c,rows,desc,color) in enumerate([('A',left,'A     保留泳池和围墙',mint),('B',right,'B     移除泳池和围墙',amber)]):
        x=30+736*j
        d.text((x,84),desc,font=font(23,True),fill=color)
        for i,f in enumerate((97,137,176)):
            y=130+i*446
            board.paste(frame('test',c,f,720),(x,y))
            d.rectangle((x+14,y+14,x+195,y+48),fill='#0c212b')
            d.text((x+24,y+30),f"F{f:03}     {rows[f-1]['z_max']:.2f} 米",font=font(20,True),fill=color,anchor='lm')
            assert rows[f-1]['cache']==f+46
            assert left[f-1]['mesh_sha256']!=right[f-1]['mesh_sha256']
    board.save(V/'impact_AB.jpg',quality=95,subsampling=0)
def tail():
    board,d=new(1516,1480,'涌潮    /    越顶后的池面与墙身','A     ·     第三版试渲     /     24 fps')
    for i,f in enumerate((234,258,288,312,336,384)):
        x,y=30+(i%2)*736,99+(i//2)*462
        board.paste(frame('drawdown','A',f,720),(x,y))
        d.text((x,y+414),f'F{f:03}     {(f-1)/24:.2f} s',font=font(19,True),fill=mint)
    board.save(V/'drawdown.jpg',quality=95,subsampling=0)
def spray():
    result={}
    for f in (137,176,234,312,384):
        path=W/'mist_on/A'/f'poolwall_{f:04}.png'
        if not path.exists():continue
        board,d=new(1060,1056,'涌潮    /    贴墙飞沫',f'F{f}    ·    24 样本    /    1000 × 440 局部')
        stats=[]
        for i,m in enumerate(('mist_off','mist_on')):
            with Image.open(W/m/'A'/path.name) as src:
                img=src.convert('RGB')
            pix=np.array(img,dtype='f')
            assert img.size==(1000,440)
            y,x=np.indices((440,1000))
            area=(x>=20)&(x<980)&(y>=.25*x+26)&(y<.25*x+146)
            assert int(area.sum())==115200
            brightness=pix[area]@[.2126,.7152,.0722]
            row={n:int((brightness>=n).sum()) for n in [150,170,185,200,215,230]}
            stats.append(row)
            d.text((30,78+484*i),('原飞沫' if i==0 else '分区减弱')+f'    /    固定斜带亮像素    {row[185]:,}',font=font(19,True),fill=[amber,mint][i])
            board.paste(img,(30,111+484*i))
        result[f]=stats
        print(f,stats,flush=True)
        board.save(V/f'spray_{f}.jpg',quality=96,subsampling=0)
    (V/'spray_counts.json').write_text(json.dumps(result,indent=2))
def movie(end):
    target=V/f'V3_A_F001-F{end:03d}_540p.mp4'
    source=W/'screen/A'
    assert all((source/f'poolwall_{f:04d}.png').is_file() for f in range(1,end+1))
    subprocess.run(['ffmpeg','-nostdin','-y','-v','error','-xerror','-framerate','24','-start_number','1','-i',str(source/'poolwall_%04d.png'),
        '-frames:v',str(end),'-an','-vf','scale=960:540:out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-crf','16','-preset','medium',
        '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(target)],check=True)
    spec=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_entries','stream=width,height,codec_name,nb_read_frames,duration,avg_frame_rate,bit_rate','-of','json',str(target)]))['streams'][0]
    assert int(spec['nb_read_frames'])==end and spec['avg_frame_rate']=='24/1' and abs(float(spec['duration'])-end/24)<1e-5
    proc=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(target),'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    errors=[]
    for f in range(1,end+1):
        rgb=np.frombuffer(proc.stdout.read(960*540*3),'u1').reshape(540,960,3)
        errors.append(round(float(np.abs(rgb-np.array(frame('screen','A',f,960),dtype='i2')).mean()),4))
    assert not proc.stdout.read() and proc.wait()==0
    print(spec,'max MAE',max(errors))
    target.with_suffix('.json').write_text(json.dumps(dict(stream=spec,mean_absolute_error=errors),indent=2))
for cmd in sys.argv[2:]:
    if cmd.isnumeric():movie(int(cmd))
    else:{'compare':compare,'tail':tail,'spray':spray}[cmd]()
