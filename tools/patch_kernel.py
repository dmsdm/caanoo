import sys,zlib,struct,binascii
src,dst=sys.argv[1],sys.argv[2]
U=bytearray(open(src,'rb').read())
hdr=U[:64]; Z=U[64:]
magic,hcrc,ts,size,load,ep,dcrc=struct.unpack_from('>IIIIIII',hdr,0)
assert magic==0x27051956 and size==len(Z)
gzoff=Z.find(b'\x1f\x8b\x08')
o=zlib.decompressobj(31); V=bytearray(o.decompress(bytes(Z[gzoff:]))); assert o.eof
gzlen=len(Z)-gzoff-len(o.unused_data)
print('gz at',gzoff,'len',gzlen,'trailing',len(o.unused_data), 'trail head',o.unused_data[:16].hex())
B=0xc0008000
P=[(0xc01391b0,'1a000036','e1a00000','read: hold branch -> nop'),
   (0xc01391b4,'e280002b','e3a0002b','read: r0=r0+0x2b -> r0=0x2b'),
   (0xc0139498,'ebfc0162','e3a00000','ioctl GET_HOLD_STATUS -> 0'),
   (0xc0155d24,'ebfb8f3f','e3a00000','touchscreen hold check -> 0'),
   (0xc015bfa8,'ebfb769e','e3a00000','haptic hold check -> 0')]
for a,old,new,why in P:
    o_=a-B; assert V[o_:o_+4]==bytes.fromhex(old)[::-1],(hex(a),V[o_:o_+4].hex())
    V[o_:o_+4]=bytes.fromhex(new)[::-1]; print('patched',hex(a),old,'->',new,why)
# reproduce original compression to make sure method is equivalent
orig_gz=bytes(Z[gzoff:gzoff+gzlen])
def gz(data,level):
    c=zlib.compressobj(level,zlib.DEFLATED,-15,9)
    body=c.compress(bytes(data))+c.flush()
    return body
ob=orig_gz[10:-8] if orig_gz[3]==0 else None
best=None
for lv in (9,8,7,6):
    for mem in (8,9):
        c=zlib.compressobj(lv,zlib.DEFLATED,-15,mem); b=c.compress(bytes(V))+c.flush()
        if best is None or len(b)<len(best): best=b
print('gzip flags',orig_gz[3],'orig deflate len',len(orig_gz)-18,'new best',len(best))
newgz=bytes(orig_gz[:10])+best+struct.pack('<II',zlib.crc32(bytes(V))&0xffffffff,len(V)&0xffffffff)
assert orig_gz[3]==0
assert len(newgz)<=gzlen,'too big by %d'%(len(newgz)-gzlen)
Z[gzoff:gzoff+gzlen]=newgz+b'\0'*(gzlen-len(newgz))
# verify
o2=zlib.decompressobj(31); assert o2.decompress(bytes(Z[gzoff:]))==bytes(V) and o2.eof
struct.pack_into('>I',hdr,24,binascii.crc32(bytes(Z))&0xffffffff)
struct.pack_into('>I',hdr,4,0); struct.pack_into('>I',hdr,4,binascii.crc32(bytes(hdr))&0xffffffff)
open(dst,'wb').write(bytes(hdr)+bytes(Z)); open(dst+'.vmlinux','wb').write(V)
print('ok size',64+len(Z))
