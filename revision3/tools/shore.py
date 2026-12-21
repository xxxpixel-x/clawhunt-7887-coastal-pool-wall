"""Original fissured shore, stationary in both solves. All distances in metres."""
import bpy,random,math,bmesh
from math import pi,cos,sin
from mathutils import Vector,noise
import surface as sh
from resort import box,mesh,place,rod
def basalt():
    if (m:=bpy.data.materials.get('Strata | littoral rock')):return m
    m,t,b=sh.base('Strata | littoral rock',(.085,.064,.049))
    p=sh.node(t,'ShaderNodeNewGeometry',-2010,210).outputs['Position']
    z=sh.plug(t,sh.node(t,'ShaderNodeSeparateXYZ',-1770,800),{0:p}).outputs[2]
    v=sh.node(t,'ShaderNodeVectorMath',-1750,300)
    v.operation='MULTIPLY'
    sh.plug(t,v,{0:p,1:(1,1,4.2)})
    n=sh.noise(t,-1500,380,2.86,v.outputs[0],6)
    a=sh.noise(t,-1500,70,24,p,6)
    c=sh.noise(t,-1500,-226,76,p,3)
    coarse=sh.op(t,'MULTIPLY_ADD',-1210,120,a,.45,n)
    grain=sh.op(t,'MULTIPLY_ADD',-1010,100,c,.29,coarse)
    amt=sh.plug(t,sh.node(t,'ShaderNodeMapRange',-780,90),{0:grain,1:.69,2:1.12,3:0,4:1}).outputs[0]
    pat=sh.op(t,'MULTIPLY_ADD',-1130,715,n,-.47,z)
    wet=sh.plug(t,sh.node(t,'ShaderNodeMapRange',-859,735),{0:pat,1:.04,2:.71,3:1,4:0}).outputs[0]
    dry=sh.color(t,-460,530,amt,(.032,.021,.016,1),(.275,.204,.143,1))
    dark=sh.color(t,-460,216,amt,(.008,.009,.007,1),(.087,.066,.042,1))
    tone=sh.color(t,-122,455,wet,dry,dark)
    rough=sh.op(t,'MULTIPLY_ADD',-129,732,wet,-.39,.78)
    sh.plug(t,b,{'Base Color':tone,'Roughness':rough,'Normal':sh.bump(t,-249,-66,grain,.108)})
    return m
def reef(rng,rock,x,y,z,size,detail=3):
    bm=bmesh.new()
    bmesh.ops.create_icosphere(bm,subdivisions=detail,radius=1.)
    data=bpy.data.meshes.new('Breakstone')
    bm.to_mesh(data)
    bm.free()
    o=bpy.data.objects.new('Reef | bedded basalt',data)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(rock)
    o.location=(x,y,z)
    a=Vector((x+18,y-23,z+9))
    for v in o.data.vertices:
        p=v.co.copy()
        warp=noise.fractal(p*2.92+a,1.07,2.1,4)
        p/=sum(abs(e)**4.3 for e in p)**(1/4.3)
        p*=1+.244*warp
        p.x+=p.z*.206
        p.y+=p.z*.121
        p.z=.36*p.z+.64*round(p.z*4)/4+.095*p.x+.055*warp
        v.co=p
    o.scale=size
    o.rotation_euler=(rng.uniform(-.18,.18),rng.uniform(-.22,.22),rng.uniform(-.45,.3))
    for f in o.data.polygons:f.use_smooth=f.normal.z<.87
def cove():
    r=random.Random(778)
    rock=basalt()
    cement=sh.stone('Cliff | cut platform',(.184,.137,.108),(.45,.381,.257),3.82,.028)
    limestone=sh.stone('Quay | pavers',(.281,.262,.223),(.69,.65,.548),8,.012)
    # Land immediately abuts the pool recess without blocking the incident wave.
    outline=[(44,-.15),(9.8,-.15),(8.25,.46),(7.1,.26),(6,.46),
        (6,12.1),(-5.48,12.1),(-5.86,13.05),(-5.2,14.25),(-3,16),(-1.5,18),(-4,22),
        (-7,24),(-9,30),(-11,47),(44,47)]
    n=len(outline)
    v=[(x,y,z) for z in (-3,2.71) for x,y in outline]
    mesh('Mainland | fixed bedrock',cement,v,[tuple(range(n)),tuple(reversed(range(n,2*n)))]+
            [(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)])
    for i in range(10):
        for j in range(14):
            box('Deck | paving',limestone,(6.394+.799*i,1.185+.814*j,2.718),(.792,.807,.064),.006)
    for i in range(14):
        for j in range(3):
            box('Pool approach',limestone,(-4.652+.812*i,12.508+.814*j,2.72),(.805,.807,.064),.008)
    for i in range(27):
        x=6.4+.62*i+r.uniform(-.19,.19)
        reef(r,rock,x,r.uniform(-.20,.285),r.uniform(-.32,.21),(.68,r.uniform(.57,1.45),r.uniform(.65,1.42)))
        reef(r,rock,x+r.uniform(-.21,.38),r.uniform(-.99,-.48),r.uniform(-.55,.12),(.59,r.uniform(.4,1.04),r.uniform(.43,.84)))
    for i in range(25):
        y=12.6+.679*i
        x=-5.37+2.72*sin((y-12)*.29)
        reef(r,rock,x,y,.31,(r.uniform(1.3,2.3),1.47,r.uniform(1,2.3)))
    for i in range(16):
        x=2.9-i*1.036
        y=17.45+i*.61
        for j in range(4):
            reef(r,rock,x+r.uniform(-.6,.6),y+j*.61,j*.95+1,(r.uniform(1.2,2.77),2.4,r.uniform(1.42,2.82)))
    for i in range(21):
        reef(r,rock,-14.8+.458*i,23.6+r.uniform(-2,2),.34,(1.7,2.1,r.uniform(.38,1.97)))
