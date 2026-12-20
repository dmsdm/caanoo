import struct,sys,lzo,os,stat
PAGE=4096
class Cram:
    def __init__(s,path):
        s.d=bytearray(open(path,'rb').read())
        magic,size,flags,fut=struct.unpack_from('<IIII',s.d,0)
        assert magic==0x28cd3d45
        s.size,s.flags=size,flags
        s.crc,s.edition,s.blocks,s.files=struct.unpack_from('<IIII',s.d,32)
        s.entries=[]
        s.walk(64,'')
    def inode(s,off):
        m,uidsz,gidnoff=struct.unpack_from('<III',s.d,off)
        mode=m&0xffff; uid=m>>16; size=uidsz&0xffffff; gid=uidsz>>24
        nl=(gidnoff&0x3f)*4; offset=(gidnoff>>6)*4
        name=bytes(s.d[off+12:off+12+nl]).rstrip(b'\0').decode('latin1')
        return mode,size,offset,name,12+nl
    def walk(s,off,path):
        mode,size,offset,name,_=s.inode(off)
        s.entries.append((path or '/',mode,size,offset,off))
        if stat.S_ISDIR(mode):
            p=offset;end=offset+size
            while p<end:
                m2,sz2,o2,n2,l=s.inode(p)
                s.walk(p,path+'/'+n2); p+=l
    def blocks_of(s,size,offset):
        nb=(size+PAGE-1)//PAGE
        ptrs=list(struct.unpack_from('<%dI'%nb,s.d,offset))
        starts=[offset+4*nb]+ptrs[:-1]
        return nb,ptrs,starts
    def read(s,path):
        e=[x for x in s.entries if x[0]==path][0]; _,mode,size,offset,_=e
        nb,ptrs,starts=s.blocks_of(size,offset); out=b''
        for st,en in zip(starts,ptrs):
            out+=lzo.decompress(bytes(s.d[st:en]),False,PAGE)
        return out[:size]
if __name__=='__main__':
    c=Cram(sys.argv[1]); print('flags %#x size %d files %d'%(c.flags,c.size,c.files),file=sys.stderr)
    if len(sys.argv)>2:
        sys.stdout.buffer.write(c.read(sys.argv[2]))
    else:
        for e in c.entries: print('%06o %8d %s'%(e[1],e[2],e[0]))
