"""Particle-to-surface maps and world-space diagnostics from evaluated caches only."""
import bpy, sys, numpy as np, hashlib, json, struct, zlib, time
import pyopenvdb as vdb
from pathlib import Path
from mathutils.kdtree import KDTree
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
import grid as g
from grid import R,H,local,side,clock
def digest(array):
    return hashlib.sha256(array.tobytes()).hexdigest()
def snapshot():
    dom=bpy.data.objects['Sea_FLIP'].evaluated_get(bpy.context.evaluated_depsgraph_get())
    p=np.empty((len(dom.data.vertices),3),'f')
    dom.data.vertices.foreach_get('co',p.ravel())
    raw=digest(p)
    mat=np.array(dom.matrix_world,dtype='f')
    p=p@mat[:3,:3].T+mat[:3,3]
    parts={}
    for ps in dom.particle_systems:
        if ps.settings.type in {'SPRAY','FOAM'}:
            q=np.empty((len(ps.particles),3),'f')
            ps.particles.foreach_get('location',q.ravel())
            parts[ps.settings.type]=q
    assert len(p)>40000 and all(np.isfinite(a).all() for a in [p,*parts.values()])
    return p,raw,parts['FOAM'],parts['SPRAY']
def density(mesh,foam):
    # Trilinear splat and gather on a 0.12 m grid with a padded border.
    shape=tuple(np.ceil((g.span+1.44)/.12).astype(int)+2)
    start=(g.origin-.72).astype('f')
    def stencil(p):
        frac,cell=np.modf((p-start)/.12)
        base=cell.astype('i')
        assert base.min()>=0 and (base.max(0)+1<shape).all()
        x,y,z=frac.T
        a,b,c=base.T
        key=(a*shape[1]+b)*shape[2]+c
        for i,u in enumerate((1-x,x)):
            for j,v in enumerate((1-y,y)):
                for k,w in enumerate((1-z,z)):
                    yield key+(i*shape[1]+j)*shape[2]+k,u*v*w
    out=np.zeros(len(mesh),'f')
    if len(foam):
        a=np.zeros(np.prod(shape),'f')
        for idx,w in stencil(foam):np.add.at(a,idx,w)
        for idx,w in stencil(mesh):out+=a[idx]*w
    return np.rint(255*out/(out+1.45)).astype('uint8')
def write_map(path,data):
    def chunk(kind,buf):
        return struct.pack('>I',len(buf))+kind+buf+struct.pack('>I',zlib.crc32(kind+buf))
    assert len(data)<=side**2, (len(data),side)
    scan=np.zeros((side,side+1),'u1')
    scan[:,1:].flat[:len(data)]=data
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',side,side,8,0,0,0,0))+chunk(b'IDAT',zlib.compress(scan[::-1].tobytes(),3))+chunk(b'IEND',b''))
def references(i):
    a=g.phi(i)
    z=g.heights(a)
    return z
def metrics(v,sp,fo,z):
    x,y,h=v.T
    mask=(abs(x)<5.45)&(y> -1.55)&(y<.66)&(h>-.9)
    crest=h[mask]
    x,y,h=sp.T
    water=local(z,sp)
    area=(abs(x)<5.45)&(y> -1.55)&(y<.66)
    high=area&(h>water+.15)&(h>.15)
    front=area&(y<-.6)&(h>water+.15)&(h>.15)
    ret=(abs(fo[:,0])<5.6)&(fo[:,1]>-3.5)&(fo[:,1]<-.6)&(abs(fo[:,2]-local(z,fo))<.25)
    return dict(z_max=float(crest.max()),z95=float(np.percentile(crest,95)),n=len(crest),
                spray_local=int(high.sum()),spray_outer=int(front.sum()),spray_above_cap=int((area&(h>2.79)).sum()),
                spray_total=len(sp),foam_total=len(fo),foam_surface=int(ret.sum()),
                over_pool_vertices=int(((np.abs(v[:,0])<4.6)&(v[:,1]>.82)&(v[:,1]<3.8)&(v[:,2]>2.64)).sum()))
def sample_wall(v):
    x,y,h=v.T
    keep=(abs(x)<6)&(y>-.39)&(y<.12)&(h>-.6)
    # Upper contact estimate in each 0.25 m facade strip.
    top=np.full(48,-.6,'f')
    np.maximum.at(top,np.floor((x[keep]+6)*4).astype(int).clip(0,47),h[keep])
    return top.clip(-.6,2.7)
def tree(q):
    t=KDTree(len(q))
    for i,p in enumerate(q):t.insert(p,i)
    t.balance()
    return t
def match(prev,cur,ids):
    if not len(prev) or not len(cur) or not len(ids):return [],[]
    back,forward=tree(prev),tree(cur)
    keep,nxt=[],[]
    for k,i in enumerate(ids):
        a=forward.find_n(prev[i],2)
        if len(a)!=2 or a[0][2]>.035 or a[1][2]-a[0][2]<.003: continue
        j=a[0][1]
        b=back.find_n(cur[j],2)
        if len(b)==2 and b[0][1]==i and b[1][2]-b[0][2]>=.003:
            keep.append(k)
            nxt.append(j)
    return keep,nxt
def motion(a,b):
    # Mutual nearest neighbours only. Base counts retain all native spray samples.
    if min(len(a),len(b))<2:return (0,0,0)
    a_tree,b_tree=tree(a),tree(b)
    up=dn=total=0
    for i,p in enumerate(a):
        first,second=b_tree.find_n(p,2)
        if first[2]>.116 or second[2]-first[2]<.007:continue
        j=first[1]
        x,y=a_tree.find_n(b[j],2)
        if x[1]!=i or y[2]-x[2]<.007:continue
        dz=float(b[j,2]-p[2])
        total+=1
        up+=int(dz>.007)
        dn+=int(dz<-.007)
    return total,up,dn
def stations(v):
    x,y,h=v.T
    result=[]
    for yc in (-5,-3,-1,-.3):
        band=h[(abs(x)<2.)&(abs(y-yc)<.22)&(h>-.9)]
        result.append(round(float(np.percentile(band,95)),4) if len(band) else None)
    return result
def contact(v):
    x,y,z=v.T
    ax=abs(x)
    cap=(ax<5.9775)&(abs(x-np.round(x))>.0225)&(y>-.092)&(y<.372)&(z>2.442)&(z<2.62)
    rail=((abs(x-.56)-.29)**2+(abs(y-1.368)-.32)**2 < .029**2)&(z>2.8)&(z<3.34)
    sides=(ax>4.93)&(ax<5.98)&(y>1.42)&(y<12.04)&(z>2.65)&(z<2.722)
    deep=(ax<5.70)&(y>.31)&(y<11.79)&((z<.91)|(((ax>5.21)|(y<1.15)|(y>10.66))&(z<2.31)))
    basin=z[(ax<3.7)&(y>2.1)&(y<9.7)&(z>1.8)]
    cross=z[(ax<4.6)&(y>.57)&(y<1.27)&(z>2.66)]
    crest=z[(ax<2.)&(y> -1.25)&(y<.4)&(z>-.6)]
    return dict(stations=stations(v),max_z=float(z.max()),mid_z=float(crest.max()) if crest.size else None,
        cap=int(cap.sum()),rail=int(rail.sum()),sideL=int((sides&(x<0)).sum()),sideR=int((sides&(x>0)).sum()),
        core=int(deep.sum()),cross=len(cross),pool_q=np.percentile(basin,[5,50,95,100]).round(4).tolist() if basin.size else [])
def plume(z,sp,prev):
    x,y,h=sp.T
    q=sp[(abs(x)<5.45)&(y>-.5)&(y<4)]
    water=local(z,q)
    dz=q[:,2]-water
    air=q[q[:,2]>np.fmax(2.64,water)+.15]
    total,up,dn=motion(prev,air)
    return dict(spray_clear=len(air),rising=up,falling=dn,airborne_pairs=total,
        wet_plus={str(cm):int((dz>cm/100).sum()) for cm in (10,15,30,50)}),air
def run(case,last):
    atlas=R/'02_assets'/case
    atlas.mkdir(exist_ok=True)
    assert case==g.case
    (H/f'grid_{case}.json').write_text(json.dumps(g.info,indent=2))
    prev_air=np.empty((0,3))
    print('GRID',g.info,flush=True)
    s=bpy.context.scene
    rows=[]
    wet=np.zeros(48,'f')
    for f in range(1,last+1):
        i=clock(f)
        path=R/f'03_cache/{case}/particles/fluid_particles_{i:04}.vdb'
        t0=time.monotonic()
        while not path.exists() or time.time()-path.stat().st_mtime<1:
            if time.monotonic()-t0>240:raise TimeoutError(path)
            time.sleep(.6)
        s.frame_set(i)
        v,raw,fo,sp=snapshot()
        z=references(i)
        row=metrics(v,sp,fo,z)
        row.update(contact(v))
        stats,prev_air=plume(z,sp,prev_air)
        row.update(stats,cache=i)
        data=density(v,fo)
        write_map(atlas/f'foam_{f:04}.png',data)
        wet=np.maximum(wet-.006,sample_wall(v))
        row.update(frame=f,mesh_sha256=raw,map_sha256=digest(data),vertices=len(v),wet=wet.round(4).tolist())
        rows.append(row)
        if f%5==0 or f in (1,7,8,46,97,137,last):print('DATA',case,f,i,len(v),len(fo),round(row['z_max'],3),row['stations'],row['pool_q'],row['cross'],row['core'],flush=True)
        for start in (198,258,312):
            if start<=f<=start+18:
                x,y,h=fo.T
                q=fo[(abs(x)<7.8)&(y> -4.2)&(y<1.4)&(abs(h-local(z,fo))<.28)]
                if f==start:
                    u,w,_=q.T
                    ids=np.where((abs(u)<7)&(w> -3.4)&(w<-.76))[0]
                    n0=len(ids)
                    tracks=q[ids][None]
                else:
                    keep,ids=match(prev,q,ids)
                    tracks=np.concatenate([tracks[:,keep,:],q[ids][None]],axis=0)
                prev=q
                if f==start+18:
                    print('TRACK',case,start,n0,len(ids),flush=True)
                    np.savez_compressed(H/f'track_{case}_{start}.npz',xyz=tracks,n0=n0)
        if f%4==0 or f==last:
            path=H/(case+'.json')
            tmp=path.with_suffix('.tmp')
            tmp.write_text(json.dumps(rows,allow_nan=False))
            tmp.replace(path)
if __name__=='__main__': run(g.case,g.frames)
