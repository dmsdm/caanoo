import sys,lzo,struct,zlib; sys.path.insert(0,sys.path[0])
from cramfs import Cram
src,dst=sys.argv[1],sys.argv[2]
c=Cram(src); d=c.d
P='/lib/modules/2.6.24/kernel/drivers/i2c/chips/ad7993.ko'
e=[x for x in c.entries if x[0]==P][0]; _,mode,size,offset,ino=e
nb,ptrs,starts=c.blocks_of(size,offset)
raw=bytearray(c.read(P))
OLD=bytes.fromhex('e2507000')[::-1]; NEW=bytes.fromhex('e3b07000')[::-1]
assert raw[0x420:0x424]==OLD
raw[0x420:0x424]=NEW
# file data region: from starts[0] to ptrs[-1]; next data begins at aligned boundary
region_end=ptrs[-1]
slack_end=(region_end+3)&~3
blocks=[]
for b in range(nb):
    pl=bytes(raw[b*4096:(b+1)*4096])
    if b==0: blocks.append(lzo.compress(pl,9,False))
    else:    blocks.append(bytes(d[starts[b]:ptrs[b]]))
    assert lzo.decompress(blocks[-1],False,4096)==pl
total=sum(map(len,blocks))
assert starts[0]+total<=slack_end, 'does not fit'
p=starts[0]; newptrs=[]
for bl in blocks:
    d[p:p+len(bl)]=bl; p+=len(bl); newptrs.append(p)
d[p:slack_end]=b'\0'*(slack_end-p)
struct.pack_into('<%dI'%nb,d,offset,*newptrs)
d[32:36]=b'\0\0\0\0'; struct.pack_into('<I',d,32,zlib.crc32(bytes(d))&0xffffffff)
open(dst,'wb').write(d)
print('ptrs',[hex(x) for x in ptrs],'->',[hex(x) for x in newptrs]); print('sum',sum(d)&0xffff,'size',len(d))
