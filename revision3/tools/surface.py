"""Native editable shaders. The single image sequence carries per-vertex samples of FOAM."""
import bpy
from pathlib import Path
from grid import R,warm,side
def node(t,kind,x,y,name=None):
    n=t.nodes.new(kind)
    n.location=x,y
    if name:n.name=n.label=name
    return n
def plug(t,n,values):
    for key,v in values.items():
        if isinstance(v,bpy.types.NodeSocket):t.links.new(v,n.inputs[key])
        else:n.inputs[key].default_value=v
    return n
def op(t,kind,x,y,*values,name=None):
    a=node(t,'ShaderNodeMath',x,y,name)
    a.operation=kind
    return plug(t,a,dict(enumerate(values))).outputs[0]
def color(t,x,y,f,a,b):
    return plug(t,node(t,'ShaderNodeMixRGB',x,y),{0:f,1:a,2:b}).outputs[0]
def noise(t,x,y,scale,vec,detail=4,motion=0):
    n=node(t,'ShaderNodeTexNoise',x,y)
    if motion:
        n.noise_dimensions='4D'
        for frame,w in ((1,0),(384,motion)):
            n.inputs['W'].default_value=w
            n.inputs['W'].keyframe_insert(data_path='default_value',frame=frame+warm)
        for k in t.animation_data.action.fcurves[-1].keyframe_points:k.interpolation='LINEAR'
    return plug(t,n,{'Scale':scale,'Vector':vec,'Detail':detail,'Roughness':.63}).outputs[0]
def bump(t,x,y,h,d):
    return plug(t,node(t,'ShaderNodeBump',x,y),{'Height':h,'Distance':d,'Strength':.4}).outputs[0]
def base(name,col,rough=.44,metal=0):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*col,1)
    m.use_nodes=True
    t=m.node_tree
    b=t.nodes['Principled BSDF']
    b.location=420,300
    t.nodes['Material Output'].location=1150,300
    plug(t,b,{'Base Color':(*col,1),'Metallic':metal,'Roughness':rough})
    return m,t,b
def solid(*a):return base(*a)[0]
def stone(name,c,d,scale,depth,wet=False):
    m,t,b=base(name,c,.66)
    pos=node(t,'ShaderNodeNewGeometry',-1820,300).outputs['Position']
    mott=noise(t,-1530,310,scale,pos,6)
    fine=noise(t,-1510,-160,64,pos,3)
    tint=color(t,-1080,280,mott,(*c,1),(*d,1))
    rough=.6
    if wet:
        # Object alpha = normalised measured contact envelope, keyed per panel.
        alpha=node(t,'ShaderNodeObjectInfo',-1560,1190,'Contact memory').outputs['Alpha']
        z=plug(t,node(t,'ShaderNodeSeparateXYZ',-1500,760),{0:pos}).outputs[2]
        pat=op(t,'MULTIPLY_ADD',-1200,880,mott,.79,-.395)
        level=op(t,'MULTIPLY_ADD',-1200,1150,alpha,3.3,-.6)
        z=op(t,'ADD',-940,850,pat,z)
        tidal=plug(t,node(t,'ShaderNodeMapRange',-680,650,'Tidal algae'),{0:z,1:.334,2:.841,3:1,4:0}).outputs[0]
        tint=color(t,-414,448,tidal,tint,(.047,.071,.035,1))
        amt=op(t,'SUBTRACT',-680,1060,level,z)
        wash=plug(t,node(t,'ShaderNodeMapRange',-410,985,'Damp stone'),{0:amt,1:-.18,2:.05,3:0,4:1}).outputs[0]
        damp=color(t,-407,207,mott,(.043,.056,.043,1),(.215,.205,.167,1))
        scale_node=node(t,'ShaderNodeVectorMath',-1760,-523)
        scale_node.operation='MULTIPLY'
        plug(t,scale_node,{0:pos,1:(1.,1.,.118)})
        runs=noise(t,-1460,-505,5.8,scale_node.outputs[0],6)
        streak=plug(t,node(t,'ShaderNodeMapRange',-1110,-430),{0:runs,1:.5,2:.664,3:.0,4:.65}).outputs[0]
        tint=color(t,-684,-234,streak,tint,damp)
        pits=plug(t,node(t,'ShaderNodeMapRange',-850,-628),{0:fine,1:.612,2:.725,3:0,4:.64}).outputs[0]
        tint=color(t,-282,-513,pits,tint,(.03,.024,.019,1))
        tint=color(t,-65,575,wash,tint,damp)
        rough=op(t,'MULTIPLY_ADD',-65,900,wash,-.44,.69)
    plug(t,b,{'Base Color':tint,'Roughness':rough,'Normal':bump(t,-150,-180,fine,depth)})
    return m
def tile():
    m,t,b=base('Lagoon • vitreous tesserae',(.02,.42,.54),.16)
    p=node(t,'ShaderNodeNewGeometry',-1000,360).outputs['Position']
    br=node(t,'ShaderNodeTexBrick',-690,325)
    br.offset=0
    plug(t,br,{'Vector':p,'Scale':1,'Brick Width':.132,'Row Height':.132,'Mortar Size':.0025,
               'Color1':(.026,.3,.35,1),'Color2':(.095,.68,.71,1),'Mortar':(.49,.76,.74,1)})
    # Refracted light pattern on the mosaic floor, below the pool surface.
    nn=noise(t,-1342,-400,3.27,p,3,2.06)
    wobble=node(t,'ShaderNodeVectorMath',-966,-297)
    wobble.operation='SCALE'
    plug(t,wobble,{0:nn.node.outputs['Color'],'Scale':.26})
    uv=node(t,'ShaderNodeVectorMath',-681,-226)
    uv.operation='ADD'
    plug(t,uv,{0:p,1:wobble.outputs[0]})
    cells=node(t,'ShaderNodeTexVoronoi',-430,-246)
    cells.feature='DISTANCE_TO_EDGE'
    plug(t,cells,{'Vector':uv.outputs[0],'Scale':2.83})
    sun=plug(t,node(t,'ShaderNodeMapRange',-134,-478),{0:cells.outputs[0],1:.007,2:.071,3:.286,4:.015}).outputs[0]
    plug(t,b,{'Base Color':br.outputs[0],'Emission Color':(.31,.85,.83,1),'Emission Strength':sun,'Normal':bump(t,0,-20,br.outputs[1],.003)})
    return m
def index_map(dom,c):
    path=R/f'02_assets/{c}/foam_0001.png'
    img=bpy.data.images.load(str(path))
    img.source='SEQUENCE'
    img.filepath='//../02_assets/'+c+'/'+path.name
    img.colorspace_settings.name='Non-Color'
    t=bpy.data.node_groups.new('FOAM | Lagrangian samples','GeometryNodeTree')
    for a in ['INPUT','OUTPUT']:t.interface.new_socket(name='Geometry',in_out=a,socket_type='NodeSocketGeometry')
    index=node(t,'GeometryNodeInputIndex',-1190,300).outputs[0]
    u=op(t,'MODULO',-910,450,index,side)
    v=op(t,'FLOOR',-705,180,op(t,'DIVIDE',-910,130,index,side))
    xy=plug(t,node(t,'ShaderNodeCombineXYZ',-170,290),{i:op(t,'MULTIPLY_ADD',-430,450-255*i,val,1/n,.5/n) for i,(val,n) in enumerate(((u,side),(v,side)))}).outputs[0]
    frame=node(t,'GeometryNodeInputSceneTime',-180,40).outputs['Frame']
    frame=op(t,'SUBTRACT',-175,-155,frame,warm,name='Shot frame')
    a=node(t,'GeometryNodeImageTexture',65,300,'Native FOAM per frame')
    a.interpolation='Closest'
    plug(t,a,{'Image':img,'Vector':xy,'Frame':frame})
    store=node(t,'GeometryNodeStoreNamedAttribute',382,697)
    store.data_type='FLOAT'
    store.domain='POINT'
    plug(t,store,{'Geometry':node(t,'NodeGroupInput',70,700).outputs[0],'Name':'foamDensity','Value':a.outputs[0]})
    geo=store.outputs[0]
    if (path.parent/'lift_0001.png').exists():
        lift=bpy.data.images.load(str(path.parent/'lift_0001.png'))
        lift.source='SEQUENCE'
        lift.filepath='//../02_assets/'+c+'/lift_0001.png'
        lift.colorspace_settings.name='Non-Color'
        q=node(t,'GeometryNodeImageTexture',373,234,'Velocity and elevation')
        q.interpolation='Closest'
        plug(t,q,{'Image':lift,'Vector':xy,'Frame':frame})
        attr=node(t,'GeometryNodeStoreNamedAttribute',666,697)
        attr.data_type='FLOAT'
        attr.domain='POINT'
        geo=plug(t,attr,{'Geometry':geo,'Name':'runupAir','Value':q.outputs[0]}).outputs[0]
    plug(t,node(t,'NodeGroupOutput',941,702),{0:geo})
    dom.modifiers.new('Foam density • mute after changing cache','NODES').node_group=t
def water(pool=False,sea=False):
    m,t,b=base('Cyan • saltwater pool' if pool else ('Pelagic • FLIP' if sea else 'Offshore water'),
               (.26,.774,.833) if pool else (.021,.059,.067),.102 if pool else .128)
    p=node(t,'ShaderNodeNewGeometry',-1810,110).outputs['Position']
    v=node(t,'ShaderNodeVectorMath',-1820,-201)
    v.operation='MULTIPLY'
    plug(t,v,{0:p,1:(.77,1.6,1.)})
    chop=noise(t,-1450,-228,.81,v.outputs[0],4,1.86)
    detail=noise(t,-1450,210,4.76 if pool else 4.25,p,2,2.2 if pool else 3.9)
    rip=op(t,'MULTIPLY_ADD',-1040,16,detail,.61,chop)
    # Keep the common FLIP mesh. Gently calm the basin shader below the crest.
    inside=0.
    depth=.035 if pool else .161
    if sea and bpy.context.scene['case']=='A':
        x,y,z=plug(t,node(t,'ShaderNodeSeparateXYZ',-2200,-1410),{0:p}).outputs
        def fade(v,lo,hi,yy):
            a=plug(t,node(t,'ShaderNodeMapRange',-1550,yy),{0:v,1:lo,2:hi,3:0.,4:1.})
            a.interpolation_type='SMOOTHSTEP'
            return a.outputs[0]
        inside=op(t,'MULTIPLY',-790,-1550,op(t,'MULTIPLY',-1190,-1300,
            fade(op(t,'ABSOLUTE',-1810,-1150,x),5.07,4.77,-1140),fade(y,1.38,1.91,-1530)),
            op(t,'MULTIPLY',-1190,-2010,fade(z,3.21,2.61,-1960),fade(y,10.63,10.19,-2410)))
        depth=op(t,'MULTIPLY_ADD',-529,-1420,inside,-.126,.161)
        plug(t,b,{'Emission Color':(.004,.105,.122,1),'Emission Strength':op(t,'MULTIPLY',-245,-1700,inside,.43)})
    norm=bump(t,-510,-75,rip,depth)
    plug(t,b,{'Normal':norm,'IOR':1.333,'Transmission Weight':.91 if pool else (.895 if sea else 0)})
    if not pool:
        # Distant water receives the same BRDF as the far rim of the basin.
        plug(t,b,{'Roughness':.109})
    if pool:
        plug(t,b,{'Emission Color':(.004,.105,.122,1),'Emission Strength':.43})
    if sea:
        sep=plug(t,node(t,'ShaderNodeSeparateXYZ',-1770,-540),{0:p}).outputs
        dist=op(t,'MAXIMUM',-1290,-718,op(t,'MULTIPLY',-1530,-626,sep[0],-1),op(t,'ADD',-1510,-903,sep[1],2))
        fade=plug(t,node(t,'ShaderNodeMapRange',-997,-675,'Outer water'),{0:dist,1:8.6,2:13.6,3:0,4:1}).outputs[0]
        plug(t,b,{'Base Color':color(t,-60,-1420,inside,(.221,.589,.628,1),(.26,.774,.833,1)),'Transmission Weight':.916})
        far=plug(t,node(t,'ShaderNodeBsdfPrincipled',558,-140,'Offshore reflection'),{
            'Base Color':(.021,.059,.067,1),'Roughness':.109,'Normal':norm,'IOR':1.333})
        sea_base=plug(t,node(t,'ShaderNodeMixShader',790,130),{0:fade,1:b.outputs[0],2:far.outputs[0]})
    out=t.nodes['Material Output']
    if sea:
        # Volume absorption only on the inner water body, for clear thin sheets.
        absorption=op(t,'MULTIPLY_ADD',-450,-605,fade,-.335,.335)
        vol=plug(t,node(t,'ShaderNodeVolumeAbsorption',376,-850),{'Color':(.012,.591,.642,1),'Density':absorption})
        plug(t,out,{'Volume':vol.outputs[0]})
        a=node(t,'ShaderNodeAttribute',-1490,1230)
        a.attribute_name='foamDensity'
        d=a.outputs['Fac']
        grains=noise(t,-1470,794,18.2,p,5,2.84)
        flecks=op(t,'MULTIPLY_ADD',-1160,791,grains,3.46,-.848)
        lace=noise(t,-1490,1740,3.75,p,5,2.3)
        openings=plug(t,node(t,'ShaderNodeMapRange',-1210,1720),{0:lace,1:.343,2:.568,3:.12,4:1.26}).outputs[0]
        weight=op(t,'MULTIPLY',-907,1120,d,op(t,'MULTIPLY',-961,1451,openings,flecks))
        factor=plug(t,node(t,'ShaderNodeMapRange',-663,1120),{0:weight,1:.108,2:.91,3:0,4:1}).outputs[0]
        vol_air=node(t,'ShaderNodeAttribute',-1280,2390,'Entrained air on rising sheets')
        vol_air.attribute_name='runupAir'
        mix_air=op(t,'MULTIPLY',-708,2090,vol_air.outputs['Fac'],
            op(t,'MULTIPLY_ADD',-947,2370,grains,1.75,-.21))
        mix_air=op(t,'MULTIPLY',-481,1858,mix_air,
            op(t,'MULTIPLY_ADD',-730,1782,openings,.61,.51))
        mix_air=op(t,'MULTIPLY',-203,2020,mix_air,.53,name='Lift • gain')
        amt=op(t,'MAXIMUM',-233,1560,factor,mix_air)
        amount=op(t,'MULTIPLY',-386,1160,amt,1,name='Foam • gain')
        foam=plug(t,node(t,'ShaderNodeBsdfPrincipled',66,1265,'Aerated crest'),{
            'Base Color':(.865,.934,.966,1),'Roughness':.58,'Normal':bump(t,-445,673,grains,.043),
            'Emission Color':(.44,.54,.56,1),'Emission Strength':.27})
        comb=plug(t,node(t,'ShaderNodeMixShader',849,532),{0:amount,1:sea_base.outputs[0],2:foam.outputs[0]})
        # Hide the vertical cut at the remote tank edge. No displacement.
        rim=plug(t,node(t,'ShaderNodeMapRange',-516,-845,'Boundary fade'),{0:dist,1:13.6,2:15.,3:0,4:1}).outputs[0]
        transparent=node(t,'ShaderNodeBsdfTransparent',880,-173)
        # Thin, unresolvable jets above the principal crest disperse into the actual spray.
        height=op(t,'ADD',-149,2660,sep[2],op(t,'MULTIPLY_ADD',-455,2530,grains,2.66,-1.33))
        air=plug(t,node(t,'ShaderNodeMapRange',187,2460,'Airborne sheet breakup'),
            {0:height,1:3.56,2:5.36,3:0.,4:.87})
        air.interpolation_type='SMOOTHSTEP'
        fade_rim=op(t,'MAXIMUM',936,1041,rim,air.outputs[0])
        join=plug(t,node(t,'ShaderNodeMixShader',1148,455),{0:fade_rim,1:comb.outputs[0],2:transparent.outputs[0]})
        out.location=(1410,520)
        plug(t,out,{'Surface':join.outputs[0]})
    return m
