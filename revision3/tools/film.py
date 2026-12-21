"""Sub-grid contact display for the cast face. The native FLIP vertices stay in flipSource.
Run in the 4.2 scene builder after the FOAM attribute has been attached.
"""
import bpy
import surface as sh

from contact_geo import guides
import retreat
def add(dom,rows):
    walls,rails=guides()
    t=bpy.data.node_groups.new('Wall | subgrid sheet display','GeometryNodeTree')
    for direction in ('INPUT','OUTPUT'):
        t.interface.new_socket(name='Geometry',in_out=direction,socket_type='NodeSocketGeometry')
    def n(kind,x,y,label=None,values=None):
        a=sh.node(t,kind,x,y,label)
        if values:sh.plug(t,a,values)
        return a
    def op(kind,x,y,*v,label=None):
        return sh.op(t,kind,x,y,*v,name=label)
    def ramp(a,x,y,start,end,label):
        m=n('ShaderNodeMapRange',x,y,label,{0:a,1:start,2:end,3:0.,4:1.})
        m.interpolation_type='SMOOTHSTEP'
        m.clamp=True
        return m.outputs[0]
    def times(x,y,a,b):return op('MULTIPLY',x,y,a,b)
    def store(geo,name,dtype,field,x,y):
        a=n('GeometryNodeStoreNamedAttribute',x,y,name)
        a.data_type=dtype
        a.domain='POINT'
        return sh.plug(t,a,{'Geometry':geo,'Name':name,'Value':field}).outputs[0]
    src=n('NodeGroupInput',-2210,1080).outputs[0]
    p=n('GeometryNodeInputPosition',-2250,660).outputs[0]
    geo=store(src,'flipSource','FLOAT_VECTOR',p,-1980,1080)
    ref=n('ShaderNodeVectorMath',-1960,635,'Domain to world')
    ref.operation='ADD'
    sh.plug(t,ref,{0:p,1:tuple(dom.location)})
    x,y,z=n('ShaderNodeSeparateXYZ',-1700,640,'Wall space',{0:ref.outputs[0]}).outputs
    def vec(kind,x,y,a,b=None):
        m=n('ShaderNodeVectorMath',x,y)
        m.operation=kind
        inputs={0:a}
        if b is not None:inputs['Scale' if kind=='SCALE' else 1]=b
        sh.plug(t,m,inputs)
        return m.outputs['Value' if kind=='DOT_PRODUCT' else 'Vector']
    def target(ob,x0,y0):
        return n('GeometryNodeObjectInfo',x0,y0,ob.name,{'Object':ob}).outputs['Geometry']
    def nearest(src,at,kind,x0,y0):
        a=n('GeometryNodeProximity',x0,y0)
        a.target_element=kind
        sh.plug(t,a,{'Geometry':src,'Sample Position':at})
        return a.outputs['Position'],a.outputs['Distance']
    world=ref.outputs[0]
    # All cover stones and facades share ONE nearest point, including at outside corners.
    envelope=target(walls,-1470,1950)
    hit,dist=nearest(envelope,world,'FACES',-1090,2070)
    normals=n('GeometryNodeInputNormal',-1480,1450).outputs[0]
    surface=n('GeometryNodeSampleNearestSurface',-1090,1620)
    surface.data_type='FLOAT_VECTOR'
    sh.plug(t,surface,{'Mesh':envelope,'Sample Position':world,'Value':normals})
    normal=surface.outputs['Value']
    delta=vec('SUBTRACT',-795,2050,world,hit)
    signed=vec('DOT_PRODUCT',-554,1780,delta,normal)
    inside=times(16,2085,op('LESS_THAN',-276,1890,signed,-.00005),op('LESS_THAN',-276,2160,dist,.185))
    # Push interior samples a millimetre clear of the closest stone.
    surface_step=vec('SUBTRACT',-34,1490,vec('SCALE',-330,1470,normal,.0015),delta)
    fix=vec('SCALE',274,1850,surface_step,inside)
    # Suppress the wash on vertical exterior surfaces and on rim tops only during retreat.
    weight=retreat.weight(t,rows,x,-1850,-1020)
    ax=op('ABSOLUTE',-1410,380,x)
    outer=ramp(ax,-1140,465,4.91,5.29,'Side aprons')
    stone=times(-745,1146,ramp(ax,-1270,1255,4.80,4.938,'Rolling over the inner lip'),
        ramp(z,-1030,1088,2.625,2.74,'Above pool waterline'))
    ends=op('MAXIMUM',-553,382,outer,stone)
    edge=ramp(y,-1150,52,1.453,1.10,'Outside pool')
    apron=op('MAXIMUM',-820,212,edge,ends)
    keep=ramp(z,-1130,-345,.08,.50,'Retain rock wash')
    near=ramp(dist,-775,730,.447,.221,'Film radius')
    fall=times(-265,151,apron,keep)
    strength=times(15,228,fall,times(-270,685,near,weight))
    thin=times(263,549,strength,op('SUBTRACT',36,782,1.,inside))
    film=vec('SCALE',572,671,delta,times(318,273,thin,-.879))
    geo=store(geo,'filmContact','FLOAT',strength,835,2390)
    offset=vec('ADD',865,1626,fix,film)
    # A single nearest centreline query covers the six curved returns and fifteen rungs.
    q=vec('ADD',1110,1366,world,offset)
    rail=target(rails,874,707)
    # At a T junction clearing a rung can put a point back inside the upright.
    disp=offset
    for pass_id in range(3):
        col=1440*pass_id
        rod,r=nearest(rail,q,'EDGES',1382+col,935)
        outward=vec('NORMALIZE',1870+col,1230,vec('SUBTRACT',1638+col,1267,q,rod))
        clear=op('MAXIMUM',1894+col,725,0.,op('SUBTRACT',1645+col,688,.0365,r))
        lift=vec('SCALE',2132+col,1014,outward,clear)
        disp=vec('ADD',2392+col,1485,disp,lift)
        if pass_id<2:q=vec('ADD',2570+col,1260,world,disp)
    out=n('GeometryNodeSetPosition',5560,2397,'Display only',{'Geometry':geo,'Offset':disp})
    sh.plug(t,n('NodeGroupOutput',5840,2400),{0:out.outputs[0]})
    mod=dom.modifiers.new('Thin film | display only','NODES')
    mod.node_group=t
    # Change only the subsurface appearance of the thin sheet. Native foam still shades on top.
    t=dom.data.materials[0].node_tree
    attr=sh.node(t,'ShaderNodeAttribute',-428,-1325,'Contact amount')
    attr.attribute_name='filmContact'
    w=attr.outputs['Fac']
    b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED' and n.name=='Principled BSDF')
    film=sh.node(t,'ShaderNodeBsdfPrincipled',328,-1354,'Thin water | reduced tint')
    sh.plug(t,film,{'Base Color':(.844,.955,.979,1),'IOR':1.333,'Transmission Weight':.992,
                   'Roughness':.082,'Normal':b.inputs['Normal'].links[0].from_socket})
    clear=sh.node(t,'ShaderNodeBsdfTransparent',360,-2076,'Thin sheet | direct light')
    clear.inputs['Color'].default_value=(.942,.983,.991,1)
    film_bsdf=sh.plug(t,sh.node(t,'ShaderNodeMixShader',680,-1406,'Thin sheet scatter'),
        {0:.868,1:film.outputs[0],2:clear.outputs[0]}).outputs[0]
    base=next(n for n in t.nodes if n.type=='MIX_SHADER' and n.inputs[1].is_linked and n.inputs[1].links[0].from_node==b)
    mix=sh.plug(t,sh.node(t,'ShaderNodeMixShader',936,-895,'Native / contact'),
        {0:w,1:b.outputs[0],2:film_bsdf})
    t.links.new(mix.outputs[0],base.inputs[1])
    dom['Contact display']='Mute Thin film to see the native surface. Subcell clearance and measured drawdown. FLIP, particles, time and topology are unchanged.'
