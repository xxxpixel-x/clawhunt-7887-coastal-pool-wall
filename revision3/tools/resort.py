"""Original architecture, handrails, tiled pool, deck equipment and warning pennant."""
import bpy,math,random
from math import cos,sin,pi
from mathutils import Vector
import surface as sh
from grid import warm
def place(o,name,m):
    o.name=name
    if m:o.data.materials.append(m)
    return o
def mesh(name,m,v,f):
    data=bpy.data.meshes.new(name)
    data.from_pydata(v,[],f)
    data.update()
    ob=bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(ob)
    return place(ob,name,m)
def box(name,m,p,d,b=.0):
    v=[(i*d[0]/2,j*d[1]/2,k*d[2]/2) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    ob=mesh(name,m,v,[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,i+4) for i in range(4)])
    ob.location=p
    if b:
        mod=ob.modifiers.new('Edge highlight','BEVEL')
        mod.width=b
        mod.segments=3
        mod.harden_normals=False
    return ob
def tube(name,m,path,r):
    d=bpy.data.curves.new(name,'CURVE')
    d.dimensions='3D'
    d.bevel_depth=r
    d.bevel_resolution=3
    d.use_fill_caps=True
    spline=d.splines.new('POLY')
    spline.points.add(len(path)-1)
    for p,q in zip(spline.points,path):p.co=(*q,1)
    o=bpy.data.objects.new(name,d)
    bpy.context.collection.objects.link(o)
    return place(o,name,m)
def rod(m,a,b,r):return tube('Fitting',m,[a,b],r)
def arch(m,x,y,axis):
    for offset in (-.29,.29):
        def pt(i,h):return (x+i*axis[0]-offset*axis[1],y+i*axis[1]+offset*axis[0],h)
        path=[pt(.32,2.72),pt(.32,3.36)]
        path.extend(pt(.32*cos(i*pi/24),3.36+.32*sin(i*pi/24)) for i in range(25))
        path.extend([pt(-.32,1.45),pt(-.19,1.36),pt(-.04,1.36)])
        tube('Ladder | polished return',m,path,.034)
        rod(m,pt(.32,2.73),pt(.32,2.775),.081)
    for i in range(5):
        h=2.48-i*.265
        rod(m,(x-.32*axis[0]+.28*axis[1],y-.32*axis[1]-.28*axis[0],h),
              (x-.32*axis[0]-.28*axis[1],y-.32*axis[1]+.28*axis[0],h),.035)
def flag(m,red,gold,x,y):
    rod(m,(x,y,2.64),(x,y,4.88),.029)
    rod(m,(x,y,2.64),(x,y,2.79),.083)
    rod(gold,(x,y,4.88),(x,y,4.96),.047)
    pos=(x+.034,y,4.63)
    bpy.ops.object.armature_add(enter_editmode=True,location=pos)
    rig=bpy.context.object
    rig.name='Wind | rescue flag'
    eb=rig.data.edit_bones
    bones=[]
    for j in range(5):
        b=eb[0] if not j else eb.new('link')
        b.name='Wind.%02d'%j
        b.head=(j*.248,0,0)
        b.tail=((j+1)*.248,0,0)
        if j:
            b.parent=bones[-1]
            b.use_connect=True
        bones.append(b)
    bpy.ops.object.mode_set(mode='OBJECT')
    rig.hide_render=True
    for i,b in enumerate(rig.pose.bones):
        b.rotation_mode='XYZ'
        for f in range(1,391,4):
            b.rotation_euler=(.055*sin(f*.27-i),.13*sin(f*.22-1.2*i),(.13 if i==0 else 0)+.2*sin(f*.27-i*1.12)+.125*cos(f*.135-1.4*i))
            b.keyframe_insert(data_path='rotation_euler',frame=f+warm)
    v=[(i*.031,.018*cos(i*.63+j*.5),(j-4)*.067*(1-.78*i/40)-.088*(i/40)**2) for i in range(41) for j in range(9)]
    o=mesh('Flag | weighted cloth',red,v,[(i,i+9,i+10,i+1) for i in range(360) if i%9!=8])
    o.data.materials.append(gold)
    o.location=pos
    groups=[o.vertex_groups.new(name=b.name) for b in rig.pose.bones]
    for i in range(41):
        for j,g in enumerate(groups):
            w=max(0,1-abs(max(0,min(4,i/8-.5))-j))
            if w:g.add(list(range(i*9,i*9+9)),w,'REPLACE')
    for p in o.data.polygons:
        p.use_smooth=True
        p.material_index=int((p.index//8)//8%2)
    o.modifiers.new('Wind bones','ARMATURE').object=rig
    o.modifiers.new('Sailcloth','SOLIDIFY').thickness=.004
def build(rows):
    from shore import reef, basalt
    rng=random.Random(2695)
    cement=sh.stone('Cast-in-place concrete | contact',(.18,.165,.139),(.69,.634,.546),2.92,.021,True)
    pale=sh.stone('Limestone cap | honed',(.355,.316,.272),(.86,.806,.697),11,.009)
    floor=sh.stone('Sandblasted travertine',(.305,.262,.203),(.766,.703,.646),6,.014)
    dark=sh.solid('Slot | graphite',(.035,.038,.032),.72)
    grout=sh.solid('Concrete | recessed joint',(.083,.074,.062),.7)
    tile=sh.tile()
    white=sh.solid('Canvas | natural',(.91,.913,.838),.57)
    red=sh.solid('Signal | vermilion',(.85,.025,.006),.47)
    steel,t,b=sh.base('316L | brushed steel',(.552,.65,.74),.222,.94)
    b.inputs['Anisotropic'].default_value=.51
    rock=basalt()
    box('RC | structural core',grout,(0,.71,-.085),(11.984,1.343,5.1),.009)
    for k in range(12):
        x=k-5.5
        for course,(lo,hi) in enumerate([(-2.55,1.253),(1.266,2.413)]):
            o=box('Cast face %02d.%d'%(k+1,course),cement,(x,.092,(lo+hi)/2),(.988,.184,hi-lo),.0065)
            for r in rows[::3]+[rows[-1]]:
                o.color[3]=max(0,min(1,(.6+sum(r['wet'][k*4:k*4+4])*.25)/3.3))
                o.keyframe_insert(data_path='color',index=3,frame=r['cache'],group='Measured contact')
        for z in (.42,.982,1.572,2.12):
            for dx in (-.327,.327):
                rod(grout,(x+dx,.001,z),(x+dx,-.001,z),.024)
                rod(dark,(x+dx,.0,z),(x+dx,-.002,z),.016)
        box('Overhang | coping',pale,(x,.14,2.531),(.995,.504,.218),.012)
        box('Shadow line',grout,(x,.034,2.417),(.995,.127,.04),.004)
        box('Plunge | waterline tile',tile,(x,1.403,1.838),(.998,.105,1.606),.005)
        for y in (.742,1.108):
            box('Textured tread',floor,(x,y,2.57),(.994,.357,.143),.007)
    box('Overflow channel',dark,(0,.47,2.516),(11.998,.19,.063))
    box('Overflow | glass tile',tile,(0,.477,2.545),(11.998,.163,.032))
    for y in (.396,.55):
        box('Linear overflow grille',steel,(0,y,2.611),(11.99,.021,.047),.004)
    for i in range(28):
        x=-5.805+i*.43
        reach=.6+.14*cos(x*2.3)+.06*sin(3.7*x)
        reef(rng,rock,x,-.22,-.47,(rng.uniform(.42,.82),reach*.91,rng.uniform(.41,.78)))
        if abs(x)>3.78 or i%3==1:
            reef(rng,rock,x,-reach,-.168,(rng.uniform(.27,.77),reach*.78,rng.uniform(.23,.64)),4)
    for i in range(16):
        reef(rng,rock,5.14+rng.uniform(-.43,1.5),rng.uniform(-1.32,-.6),-.11,
            (rng.uniform(.38,.92),rng.uniform(.38,.76),rng.uniform(.43,.88)),4)
    # Flush edge with a sunken mosaic basin and broad steps on the landward side.
    box('Pool | mosaic floor',tile,(0,6.,1.112),(10.25,9.33,.2))
    for i in range(4):
        box('Submerged step',tile,(4.752-i*.305,2.462,1.756-.152*i),(.316,2.025,1.081-i*.304),.008)
    # Pool and ocean share the solved surface.
    blue=sh.solid('Skimmer | ceramic',(.004,.093,.112),.188)
    def post(x,y):
        rod(steel,(x,y,2.634),(x,y,3.557),.022)
        rod(steel,(x,y,2.731),(x,y,2.79),.049)
    for i in (-1,1):
        box('Terrace | RC',cement,(i*5.463,6.745,.076),(1.074,10.71,5.105),.012)
        box('Inner pool | mosaic return',tile,(i*4.922,5.939,1.911),(.039,8.98,1.58),.004)
        for j in range(13):
            for dx in (5.18,5.73):
                box('Coping',pale,(i*dx,1.395+(j+.5)*.823,2.686),(.542,.815,.112),.008)
        arch(steel,4.89*i,3.94 if i==1 else 8.6,(i,0))
        for j in range(8):post(i*5.84,1.77+1.45*j)
        for z in (3.107,3.552):rod(steel,(i*5.84,1.77,z),(i*5.84,11.92,z),.023)
    box('Rear | concrete',cement,(0,11.237,.09),(10.,1.715,5.09))
    box('Inner pool | far mosaic edge',tile,(0,10.37,1.91),(9.89,.038,1.58))
    for x in (-4.,-1.4,1.4,4.):box('Skimmer mouth',blue,(x,10.345,2.59),(.28,.017,.109),.004)
    for i in range(12):
        for j in range(2):box('Stone paver',floor,((i-5.5)*.818,10.842+j*.831,2.686),(.811,.824,.112),.008)
    for x in range(-5,6):post(x,11.92)
    for z in (3.107,3.552):rod(steel,(-5.85,11.92,z),(5.85,11.92,z),.023)
    arch(steel,.56,1.368,(0,-1))
    # The socket and ladder foot plates sit flush with the lower apron.
    for x in (.27,.85):rod(steel,(x,1.048,2.63),(x,1.048,2.78),.044)
    flag(steel,red,white,-5.59,.85)
    for sign in (-1,1):
        x0=sign*5.76
        for x in [x0,x0-sign*.98]:
            rod(steel,(x,.718,2.635),(x,.718,3.387),.023)
            rod(steel,(x,.718,2.63),(x,.718,2.68),.059)
        for z in (2.995,3.387):
            rod(steel,(x0,.718,z),(x0-sign*.98,.718,z),.022)
            rod(steel,(x0,.718,z),(x0,1.772,z),.022)
        rod(steel,(x0,1.772,2.724),(x0,1.772,3.391),.023)
