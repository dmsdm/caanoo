"""Read a cramfs(LZO) image into a tree and rebuild it like util-linux mkcramfs."""
import struct,stat,zlib,lzo
PAGE=4096
class Node:
    __slots__=('name','mode','uid','gid','size','data','children','_ioff','_doff')
    def __init__(s,name,mode,uid,gid,size=0,data=None,children=None):
        s.name=name;s.mode=mode;s.uid=uid;s.gid=gid;s.size=size;s.data=data;s.children=children
def _inode(d,off):
    m,us,go=struct.unpack_from('<III',d,off)
    mode=m&0xffff;uid=m>>16;size=us&0xffffff;gid=us>>24
    nl=(go&0x3f)*4;doff=(go>>6)*4
    name=bytes(d[off+12:off+12+nl]).rstrip(b'\0')
    return mode,uid,gid,size,doff,name,12+nl
def _read_data(d,size,doff):
    nb=(size+PAGE-1)//PAGE
    ptrs=struct.unpack_from('<%dI'%nb,d,doff); st=doff+4*nb; out=b''
    for p in ptrs:
        out+=lzo.decompress(bytes(d[st:p]),False,PAGE); st=p
    return out[:size]
def read_image(path):
    d=open(path,'rb').read()
    hdr=d[:0x40]
    def build(off):
        mode,uid,gid,size,doff,name,l=_inode(d,off)
        n=Node(name,mode,uid,gid,size)
        if stat.S_ISDIR(mode):
            n.children=[];p=doff
            while p<doff+size:
                n.children.append(build(p)); p+=_inode(d,p)[6]
        elif stat.S_ISREG(mode) or stat.S_ISLNK(mode):
            n.data=_read_data(d,size,doff) if size else b''
        return n
    root=build(0x40)
    return root,hdr
def find(root,path):
    n=root
    for part in path.strip('/').split('/'):
        n=[c for c in n.children if c.name==part.encode()][0]
    return n
def build_image(root,hdr,level=9,pad=PAGE):
    buf=bytearray(64+12)
    files=[0];blocks=[0]
    def inode_bytes(n,doff):
        nl=(len(n.name)+3)//4
        size=n.size if not (stat.S_ISREG(n.mode) or stat.S_ISLNK(n.mode) or stat.S_ISDIR(n.mode)) else n.size
        assert doff%4==0 and doff>>2 < (1<<26) and size < (1<<24)
        return struct.pack('<III',(n.uid<<16)|n.mode,(n.gid<<24)|size,(doff>>2)<<6|nl)+n.name+b'\0'*(nl*4-len(n.name))
    def count(n):
        files[0]+=1
        for c in (n.children or []): count(c)
    count(root)
    # sizes
    def fix(n):
        if stat.S_ISDIR(n.mode):
            n.children.sort(key=lambda c:c.name)
            for c in n.children: fix(c)
            n.size=sum(12+((len(c.name)+3)//4)*4 for c in n.children)
        elif stat.S_ISREG(n.mode) or stat.S_ISLNK(n.mode):
            n.size=len(n.data)
    fix(root)
    for n in _walk(root): n._ioff=None;n._doff=0
    root._ioff=64
    # directory structure (util-linux write_directory_structure)
    off=64+12; stack=[]; entries=root.children if root.children else None
    if root.children: root._doff=off
    cur=root.children
    while True:
        ds=len(stack)
        for e in (cur or []):
            e._ioff=off; ib=inode_bytes(e,0); buf+=ib; off+=len(ib)
            if e.children: stack.append(e)
        stack[ds:]=stack[ds:][::-1]
        if not stack: break
        dnode=stack.pop(); dnode._doff=off; cur=dnode.children
    # data (DFS, dedupe against earlier identical)
    seen={}
    def wdata(n):
        nonlocal off
        for e in n.children:
            if (stat.S_ISREG(e.mode) or stat.S_ISLNK(e.mode)) and e.data:
                key=(len(e.data),e.data)
                if key in seen: e._doff=seen[key]; continue
                e._doff=off; seen[key]=off
                nb=(len(e.data)+PAGE-1)//PAGE
                ptrpos=off; buf.extend(b'\0'*(4*nb)); off+=4*nb; ptrs=[]
                for b in range(nb):
                    z=lzo.compress(e.data[b*PAGE:(b+1)*PAGE],level,False); buf.extend(z); off+=len(z); ptrs.append(off); blocks[0]+=1
                struct.pack_into('<%dI'%nb,buf,ptrpos,*ptrs)
                al=(off+3)&~3; buf.extend(b'\0'*(al-off)); off=al
            elif e.children: wdata(e)
    if root.children: wdata(root)
    # patch inodes with data offsets
    for n in _walk(root):
        ib=inode_bytes(n,n._doff); buf[n._ioff:n._ioff+len(ib)]=ib
    total=((off+pad-1)//pad)*pad if pad else off
    buf.extend(b'\0'*(total-off))
    buf[0:64]=hdr[0:64]
    struct.pack_into('<I',buf,4,total)
    struct.pack_into('<II',buf,40,blocks[0],files[0])
    struct.pack_into('<I',buf,32,0)
    struct.pack_into('<I',buf,32,zlib.crc32(bytes(buf))&0xffffffff)
    return bytes(buf)
def _walk(n):
    yield n
    for c in (n.children or []): yield from _walk(c)
