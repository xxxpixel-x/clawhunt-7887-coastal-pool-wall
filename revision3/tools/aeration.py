"""Map the cached MAC velocity to the unclipped FLIP surface. Mesh velocity is empty on this build."""
from pathlib import Path
import sys,json,time,gzip,numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from grid import R,H,case,dx,shape,origin,span,frames,clock,vdb
from measure import digest,write_map
from retreat import smooth
folder=R/'02_assets'/case
def sample(f):
    t=clock(f)
    mesh=R/f'03_cache/{case}/mesh/fluid_mesh_{t:04}.bobj.gz'
    with gzip.open(mesh) as inp:
        n=int.from_bytes(inp.read(4),'little')
        p=np.frombuffer(inp.read(n*12),'f').reshape(n,3)
    # Mantaflow stores bobj positions relative to the longest side and tank centre.
    world=p*np.float32(span.max())+(origin+span/2).astype('f')
    x,y,z=world.T
    mask=(z>1.92)&(abs(x)<6.6)&(y>-2.6)&(y<10.5)
    weight=np.zeros(n,'u1')
    if mask.any():
        field=np.zeros((*shape,3),'f')
        g=vdb.read(str(R/f'03_cache/{case}/data/fluid_data_{t:04}.vdb'),'velocity')
        assert g.metadata['file_base_resolution']==shape
        g.copyToArray(field)
        # Cell-centred average of staggered components, trilinear on the evaluated vertices.
        q=((world[mask]-origin)/dx-.5).clip(0,np.array(shape)-1.001)
        i=np.floor(q).astype('i')
        u,v,w=(q-i).T
        vel=np.zeros_like(q)
        for a,wa in enumerate((1-u,u)):
            for b,wb in enumerate((1-v,v)):
                for c,wc in enumerate((1-w,w)):
                    idx=i+[a,b,c]
                    val=field[tuple(idx.T)].copy()
                    for axis in range(3):
                        j=idx.copy()
                        j[:,axis]=np.minimum(shape[axis]-1,j[:,axis]+1)
                        val[:,axis]=(val[:,axis]+field[tuple(j.T)][:,axis])*.5
                    vel+=val*(wa*wb*wc)[:,None]
        speed=np.linalg.norm(vel,axis=1)
        agitation=.54*smooth(1.2,8.6,speed)+.46*smooth(.4,6.2,abs(vel[:,2]))
        h=smooth(1.92,3.47,z[mask])
        # Residual entrained air at the top of the arc. A calm filled pool stays clear.
        amount=h*(.34*smooth(2.66,4.1,z[mask])+.88*agitation)
        amount*=smooth(-2.6,-1.22,y[mask])*smooth(10.5,9.6,y[mask])*smooth(6.6,5.8,abs(x[mask]))
        weight[mask]=np.rint(255*np.clip(amount,0,1)).astype('u1')
    write_map(folder/f'lift_{f:04}.png',weight)
    return dict(frame=f,vertices=n,active=int((weight>0).sum()),strong=int((weight>128).sum()),sha256=digest(weight))
if __name__=='__main__':
    args=list(map(int,sys.argv[sys.argv.index('--')+1:]))
    rows=[]
    for i in (args or range(1,frames+1)):
        start=time.monotonic()
        while not (folder/f'foam_{i:04}.png').is_file():
            if time.monotonic()-start>300:raise TimeoutError(i)
            time.sleep(1)
        rows.append(sample(i))
        if i%12==0 or i in (1,97,137,176,234,312,384) or args:print(rows[-1],flush=True)
        if not args and (i%10==0 or i==frames):
            (H/f'lift_{case}.json').write_text(json.dumps(rows))
