"""Reduce only the stagnant near-wall part of SPRAY. FOAM remains a separate system."""
import surface as sh
import retreat
def attach(t,rows):
    def op(k,x,y,*vals):
        return sh.op(t,k,x,y,*vals)
    def ramp(v,a,b,x,y):
        n=sh.plug(t,sh.node(t,'ShaderNodeMapRange',x,y),{0:v,1:a,2:b,3:1.,4:0.})
        n.interpolation_type='SMOOTHSTEP'
        return n.outputs[0]
    pos=sh.node(t,'ShaderNodeNewGeometry',-2900,100).outputs['Position']
    x,y,z=sh.plug(t,sh.node(t,'ShaderNodeSeparateXYZ',-2670,130),{0:pos}).outputs
    local=retreat.weight(t,rows,x,-2380,1000)
    ax=op('ABSOLUTE',-2390,96,x)
    ay=op('ABSOLUTE',-2390,-176,y)
    mid=op('MULTIPLY',-1560,-563,ramp(z,.69,.28,-2100,-711),ramp(z,2.37,2.73,-2100,-1090))
    face=op('MULTIPLY',-1590,26,ramp(ax,5.94,6.25,-2100,61),ramp(ay,.38,1.05,-2100,-321))
    edge=op('ABSOLUTE',-2150,-1500,op('SUBTRACT',-2420,-1480,ax,6))
    ends=op('MULTIPLY',-1530,-1100,ramp(edge,.185,.49,-1970,-1500),
        op('MULTIPLY',-1740,-1860,ramp(y,-.04,-.38,-2150,-1860),ramp(y,11.6,12.2,-2150,-2230)))
    both=op('MAXIMUM',-1210,-166,face,ends)
    w=op('MULTIPLY',-667,70,local,op('MULTIPLY',-920,-192,both,mid))
    bs=t.nodes['Principled BSDF']
    sh.plug(t,bs,{'Emission Strength':op('SUBTRACT',-74,471,.66,op('MULTIPLY',-357,415,.64,w))})
    tr=sh.node(t,'ShaderNodeBsdfTransparent',420,664)
    mix=sh.plug(t,sh.node(t,'ShaderNodeMixShader',864,512,'Local spray / retreat'),{
        0:op('MULTIPLY',40,877,.935,w),1:bs.outputs[0],2:tr.outputs[0]})
    sh.plug(t,t.nodes['Material Output'],{'Surface':mix.outputs[0]})
