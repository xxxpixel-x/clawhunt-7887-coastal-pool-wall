"""Contact board from original full-size production renders. No provisional snapshots."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,struct,sys,hashlib
import numpy as np
V=Path(__file__).resolve().parents[1]
cfg=json.loads((V/'VERSION.json').read_text())
R=V/'runs'/cfg['run']
def font(n,b=False):
    return ImageFont.truetype('msyh'+('bd' if b else '')+'.ttc',n)
def paint():
    labels=[(1,'入画'),(7,'浪脊推进'),(8,'连续性检查'),(15,'浪面展开'),(30,'碎浪'),
        (46,'接近围墙'),(97,'正面撞墙'),(137,'水片冲高'),(176,'浪头翻卷'),(234,'回落'),
        (258,'越顶入池'),(288,'池面扩散'),(312,'墙身露出'),(336,'退水'),(384,'余波')]
    board=Image.new('RGB',(1992,2198),'#0c212b')
    draw=ImageDraw.Draw(board)
    draw.text((23,20),'涌潮    /    第三版',font=font(36,True),fill='#f6f8f8')
    draw.text((1965,46),'A    有墙     /     1920 × 1080     /     24 fps     /     64 样本',font=font(23),fill='#aac6c9',anchor='rm')
    data={}
    for j,(f,title) in enumerate(labels):
        path=R/f'04_render/shot_01/poolwall_{f:04d}.png'
        raw=path.read_bytes()
        assert struct.unpack('>IIBB',raw[16:26])==(1920,1080,16,2)
        assert b'File\x00' not in raw[:512]
        x,y=24+652*(j%3),92+420*(j//3)
        with Image.open(path) as p:
            pix=p.convert('RGB')
            board.paste(pix.resize((640,360),Image.Resampling.LANCZOS),(x,y))
            data[f]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
        draw.text((x,y+369),f'F{f:03}',fill='#83ded2',font=font(22,True))
        draw.text((x+84,y+369),title,fill='#e1edef',font=font(22))
        draw.text((x+637,y+386),f'{(f-1)/24:.2f} s',fill='#aac6c9',font=font(20),anchor='rm')
    board.save(R/'preview/V3_A_15.jpg',quality=95,subsampling=0)
    (R/'preview/keyframes.json').write_text(json.dumps(data,indent=2))
    for f in (7,8,15,30,46,97,137,176,234,312,384):
        print('FRAME',f,data[f]['bytes'])
if __name__=='__main__':paint()
