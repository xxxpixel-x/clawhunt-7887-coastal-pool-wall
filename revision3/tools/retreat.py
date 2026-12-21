"""Smooth the recession independently in three parts of the facade using measured contact."""
import numpy as np,json
from grid import H,case
import surface as sh
def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)
def envelopes(rows):
    # Start after the largest run-up. The crest height is measured on the front, not the pool fill.
    heights=np.array([r['z95'] for r in rows])
    peak=int(np.argmax(heights))
    gain=smooth(peak+20,peak+62,np.arange(len(rows)))*smooth(3.13,2.32,heights)
    if heights.max()<2.64:gain*=0
    wet=np.array([r['wet'] for r in rows]).reshape(len(rows),3,16)
    levels=np.max(wet,axis=2)
    path=H/'zones.json'
    if case=='A' and path.exists():
        records=json.loads(path.read_text())
        # The number of elevated samples is converted to a common pitch.
        # Restore the contact band only once each bay has actually cleared.
        elevated=np.array([r['bays'] for r in records[:len(rows)]])
        if len(elevated)<len(rows):
            elevated=np.pad(elevated,((0,len(rows)-len(elevated)),(0,0)),mode='edge')
        passed=smooth(3.,10.,np.maximum.accumulate(elevated,axis=0))
        quiet=smooth(2.8,.12,elevated)
        signal=passed*quiet*smooth(peak+20,peak+62,np.arange(len(rows)))[:,None]
    else:
        signal=gain[:,None]*smooth(1.18,2.55,np.maximum.accumulate(levels,axis=0))
    return np.stack([np.convolve(np.pad(q,5,mode='edge'),np.array([1,2,3,4,5,6,5,4,3,2,1])/36,'valid') for q in signal.T])
def weight(t,rows,x,x0,y0):
    def op(k,px,py,*args):
        return sh.op(t,k,x0+px,y0+py,*args)
    vals=[]
    for j,curve in enumerate(envelopes(rows)):
        value=sh.node(t,'ShaderNodeValue',x0,y0-j*210,'Measured drawdown / '+('west','centre','east')[j]).outputs[0]
        for i in sorted(set([*range(0,len(rows),3),len(rows)-1])):
            value.default_value=float(curve[i])
            value.keyframe_insert(data_path='default_value',frame=rows[i]['cache'])
        for k in t.animation_data.action.fcurves[-1].keyframe_points:k.interpolation='LINEAR'
        vals.append(value)
    a=vals[0]
    for j,cut in enumerate((-2,2)):
        u=sh.plug(t,sh.node(t,'ShaderNodeMapRange',x0+250+j*700,y0-580),{0:x,1:cut-1.45,2:cut+1.45,3:0.,4:1.})
        u.interpolation_type='SMOOTHSTEP'
        diff=op('SUBTRACT',250+j*700,-210,vals[j+1],a)
        a=op('MULTIPLY_ADD',500+j*700,-110,diff,u.outputs[0],a)
    return a
