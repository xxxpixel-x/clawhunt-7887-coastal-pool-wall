"""Review the same lower-left crop and consecutive-frame changes in delivery time."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np,subprocess,json,csv,sys
v3=Path(__file__).resolve().parents[1]
run=v3/'runs'/sys.argv[1]
dest=run/'preview'
source=[v3.parent/'BB2695_CoastalPoolWall_WaveHit/04_render/shot_01',run/'work/screen/A']
def picture(k,i):
    with Image.open(source[k]/f'poolwall_{i:04d}.png') as im:
        return im.convert('RGB').resize((960,540),Image.Resampling.LANCZOS)
def crop(k,i):
    return picture(k,i).crop((0,324,384,540))
def font(n,b=False):
    return ImageFont.truetype('msyh'+('bd' if b else '')+'.ttc',n)
def board():
    frames=[1,7,8,15,30,46]
    board=Image.new('RGB',(1244,1018),'#0c212b')
    d=ImageDraw.Draw(board)
    d.text((33,18),'涌潮    /    开场左下角',fill='#f5f7f8',font=font(30,True))
    d.text((1211,42),'A     ·     24 fps     /     960 × 540  同位置裁切',fill='#9fb9be',font=font(17),anchor='rm')
    for j,(label,color) in enumerate([('第二版   ·   原始交付帧缩小','#c6d8de'),('第三版   ·   预热后试渲','#73dbc4')]):
        d.text((33,75+468*j),label,fill=color,font=font(21,True))
        for t,f in enumerate(frames):
            x,y=33+t%3*396,114+468*j+(t//3)*208
            board.paste(crop(j,f).resize((384,198),box=(0,18,384,216)),(x,y))
            d.rectangle((x+8,y+8,x+72,y+35),fill='#0c212b')
            d.text((x+40,y+21),f'F{f:02d}',font=font(16,True),fill=color,anchor='mm')
    board.save(dest/'opening_compare.jpg',quality=95,subsampling=0)
def transitions():
    records=[]
    for k in (0,1):
        prev=np.array(crop(k,1),'i2')
        for f in range(2,47):
            cur=np.array(crop(k,f),'i2')
            diff=np.abs(cur-prev)
            records.append(dict(version=k+2,frame=f,mean_rgb_change=round(float(diff.mean()),4),
                large_delta_px=int((diff.mean(axis=2)>40).sum())))
            prev=cur
        seq=records[-45:]
        print('F7-8',seq[6],'Max mean',max(seq,key=lambda r:r['mean_rgb_change']),'Max pixels',max(seq,key=lambda r:r['large_delta_px']))
    with (dest/'opening_deltas.csv').open('w',newline='') as file:
        w=csv.DictWriter(file,fieldnames=records[0].keys())
        w.writeheader()
        w.writerows(records)
def movie():
    path=dest/'opening_F001-F046.mp4'
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-nostdin','-y','-framerate','24','-start_number','1',
        '-i',str(source[1]/'poolwall_%04d.png'),'-frames:v','46','-an','-vf','scale=960:540:out_color_matrix=bt709:out_range=tv,format=yuv420p',
        '-c:v','libx264','-crf','15','-preset','medium','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(path)],check=True)
    s=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_entries','stream=codec_name,width,height,avg_frame_rate,nb_read_frames,duration','-of','json',str(path)]))['streams'][0]
    assert (s['width'],s['height'],s['avg_frame_rate'],s['nb_read_frames'])==(960,540,'24/1','46')
    proc=subprocess.Popen(['ffmpeg','-loglevel','error','-xerror','-i',str(path),'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    errors=[]
    for i in range(1,47):
        pix=np.frombuffer(proc.stdout.read(960*540*3),np.uint8).reshape(540,960,3)
        errors.append(round(float(np.abs(pix-np.array(picture(1,i),'i2')).mean()),4))
    assert not proc.stdout.read() and proc.wait()==0
    print(s,'max MAE',max(errors))
    (dest/'opening_decode.json').write_text(json.dumps(dict(stream=s,mae=errors),indent=2))
if __name__=='__main__':
    board()
    movie()
    transitions()
