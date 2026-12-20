import sys,struct
src,cave,dst=sys.argv[1:4]
d=bytearray(open(src,'rb').read()); code=open(cave,'rb').read()
CAVE_VA=0x140450; STATE=0x5785d0; STATE_LEN=12
# program headers
e_phoff,=struct.unpack_from('<I',d,0x1c); e_phentsize,e_phnum=struct.unpack_from('<HH',d,0x2a)
loads=[]
for i in range(e_phnum):
    o=e_phoff+i*e_phentsize
    t,off,va,pa,fs,ms,fl,al=struct.unpack_from('<8I',d,o)
    if t==1: loads.append((o,off,va,fs,ms))
(to,toff,tva,tfs,tms),(do_,doff,dva,dfs,dms)=loads
assert tva+tfs==CAVE_VA and toff+tfs==CAVE_VA-tva, 'text end mismatch'
end=toff+tfs+len(code)
assert end<=doff, 'cave too big'
assert all(b==0 for b in d[toff+tfs:end]), 'gap not empty'
d[toff+tfs:end]=code
nt=tfs+len(code)
struct.pack_into('<I',d,to+16,nt); struct.pack_into('<I',d,to+20,nt)
assert dva+dms<=STATE
nd=STATE+STATE_LEN-dva
struct.pack_into('<I',d,do_+20,nd)
# redirect call at 0x39168: bl 0x10a24 -> bl CAVE
site=0x39168; so=site-tva+toff
w,=struct.unpack_from('<I',d,so)
imm=w&0xffffff
imm=imm-(1<<24) if imm&0x800000 else imm
assert (w>>24)==0xeb and site+8+(imm<<2)==0x10a24, hex(w)
off=(CAVE_VA-(site+8))>>2
struct.pack_into('<I',d,so,0xeb000000|(off&0xffffff))
open(dst,'wb').write(d)
print('text filesz %#x->%#x, data memsz %#x->%#x, call %#x -> bl %#x'%(tfs,nt,dms,nd,site,CAVE_VA))
