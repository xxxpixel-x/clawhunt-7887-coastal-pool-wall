"""Remove only Blender's File text field. Check the IDAT payloads on disk before and after."""
from pathlib import Path
import hashlib,struct,csv,zlib
def inspect(data):
    assert data[:8]==b'\x89PNG\r\n\x1a\n'
    i=8
    removals=[]
    h=hashlib.sha256()
    while i<len(data):
        n,k=struct.unpack_from('>I4s',data,i)
        end=i+12+n
        assert end<=len(data)
        if k==b'IDAT':h.update(memoryview(data)[i+8:end-4])
        elif k==b'tEXt' and data[i+8:i+13]==b'File\0':
            assert zlib.crc32(data[i+4:end-4])==struct.unpack_from('>I',data,end-4)[0]
            removals.append((i,end))
        i=end
    assert i==len(data) and k==b'IEND'
    return h.hexdigest(),removals
def clear(p):
    data=p.read_bytes()
    before,items=inspect(data)
    if items:
        assert len(items)==1
        i,j=items[0]
        tmp=p.with_suffix('.metadata-part')
        with tmp.open('xb') as out:
            out.write(data[:i])
            out.write(memoryview(data)[j:])
        after,extra=inspect(tmp.read_bytes())
        assert before==after and not extra
        tmp.replace(p)
    else:after=before
    return (p.name,len(data),p.stat().st_size,len(items),before,after)
