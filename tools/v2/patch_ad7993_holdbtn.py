import sys,struct
from elftools.elf.elffile import ELFFile
src,dst=sys.argv[1:3]
d=bytearray(open(src,'rb').read())
e=ELFFile(open(src,'rb')); t=e.get_section_by_name('.text'); toff=t['sh_offset']
rel={r['r_offset'] for r in e.get_section_by_name('.rel.text').iter_relocations()}
P=[(0x3c8,'e2507000','e2507000','subs r7,r0,#0 (оригинал, читаем HOLD)'),
   (0x3d0,'13a01001','e1a00000','nop: не уходим в ветку "только HOLD"'),
   (0x3d4,'15140030','e1a00000','nop'),
   (0x3d8,'159f2268','e1a00000','nop'),
   (0x3dc,'11a03001','e1a00000','nop'),
   (0x3e0,'1a000096','e1a00000','nop (был bne на выход)'),
   (0x400,'e1a00007','e3a00000','apply_calibration(ABS_X=0,...) вместо r7'),
   (0x450,'01a04007','03a04000','moveq r4,#0 вместо r7')]
for a,old,new,why in P:
    assert a not in rel
    o=toff+a; assert d[o:o+4]==bytes.fromhex(old)[::-1],(hex(a),d[o:o+4][::-1].hex())
    d[o:o+4]=bytes.fromhex(new)[::-1]
open(dst,'wb').write(d); print('ok')
