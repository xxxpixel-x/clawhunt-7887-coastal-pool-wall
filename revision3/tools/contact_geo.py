"""The visible structural envelope, in world coordinates. No simulation components."""
import bpy
from mathutils import Vector
def guides():
    def make(label,v,e,f):
        mesh=bpy.data.meshes.new(label)
        mesh.from_pydata(v,e,f)
        mesh.update()
        ob=bpy.data.objects.new(label,mesh)
        bpy.context.collection.objects.link(ob)
        ob.hide_render=True
        ob.display_type='WIRE'
        return ob
    pts=[]
    faces=[]
    def plane(axis,side,u0,u1,v0,v1,direction):
        vert=[]
        j,k=[i for i in range(3) if i!=axis]
        for u,v in [(u0,v0),(u1,v0),(u1,v1),(u0,v1)]:
            p=Vector()
            p[axis]=side
            p[j]=u
            p[k]=v
            vert.append(p)
        if (vert[1]-vert[0]).cross(vert[2]-vert[0])[axis]*direction<0:vert.reverse()
        faces.append(tuple(range(len(pts),len(pts)+4)))
        pts.extend(vert)
    plane(1,0,-6,6,-.5,2.422,-1)
    plane(2,2.422,-6,6,-.112,0,-1)
    plane(1,-.112,-6,6,2.422,2.64,-1)
    plane(2,2.642,-6,6,-.112,1.395,1)
    plane(2,2.642,-4.903,4.903,1.395,1.456,1)
    plane(1,1.456,-4.903,4.903,1.212,2.642,1)
    for i in (-1,1):
        lo,hi=sorted((i*4.903,i*6))
        plane(0,6*i,0,1.395,-.5,2.642,i)
        plane(0,6*i,-.112,0,2.422,2.642,i)
        plane(0,6*i,1.395,12.1,-.5,2.742,i)
        plane(0,4.903*i,1.456,10.35,1.212,2.742,-i)
        plane(1,1.395,lo,hi,2.642,2.742,-1)
        plane(2,2.742,lo,hi,1.395,12.10,1)
    plane(1,10.35,-4.903,4.903,1.212,2.742,-1)
    plane(2,2.742,-4.903,4.903,10.35,12.10,1)
    plane(1,12.10,-6,6,-.5,2.742,1)
    envelope=make('Contact | structural envelope',pts,[],faces)
    verts=[]
    edges=[]
    for ob in bpy.data.objects:
        if ob.type!='CURVE':continue
        if not ob.name.startswith('Ladder | polished return') and not (ob.name.startswith('Fitting') and abs(ob.data.bevel_depth-.035)<1e-5):continue
        path=[tuple(p.co.xyz) for p in ob.data.splines[0].points]
        for a,b in zip(path,path[1:]):
            if a==b:continue
            edges.append((len(verts),len(verts)+1))
            verts.extend([a,b])
    assert len(edges)>155
    return envelope,make('Contact | rails and rungs',verts,edges,[])
