from unicorn import *
from unicorn.arm_const import *
code=open('batt.bin','rb').read()
CAVE=0x140450; STATE=0x5785d0; ORIG=0x10a24; STOP=0x20000
def run(content, state_reset=False, fail_open=False):
    global mu
    if state_reset:
        mu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
        mu.mem_map(0x10000,0x10000); mu.mem_map(0x140000,0x2000); mu.mem_map(0x578000,0x1000); mu.mem_map(0x7f000000,0x10000)
        mu.mem_write(CAVE,code)
        # fake original: mov r0,#2 ; bx lr  (returns level 2)
        mu.mem_write(ORIG, bytes.fromhex('0200a0e3')+bytes.fromhex('1eff2fe1'))
        def hook(uc,intno,ud):
            r7=uc.reg_read(UC_ARM_REG_R7)
            if r7==5:
                path=uc.mem_read(uc.reg_read(UC_ARM_REG_R0),64).split(b'\0')[0]
                assert path==b'/sys/class/misc/pollux_batt/battary_val',path
                uc.reg_write(UC_ARM_REG_R0, -2 & 0xffffffff if ud['fail'] else 7)
            elif r7==3:
                buf=uc.reg_read(UC_ARM_REG_R1); n=uc.reg_read(UC_ARM_REG_R2)
                data=ud['content'][:n]; uc.mem_write(buf,data); uc.reg_write(UC_ARM_REG_R0,len(data))
            elif r7==6: uc.reg_write(UC_ARM_REG_R0,0)
            else: raise Exception('syscall %d'%r7)
        mu.ud={'content':b'','fail':False}
        mu.hook_add(UC_HOOK_INTR,hook,mu.ud)
    mu.ud['content']=content; mu.ud['fail']=fail_open
    mu.reg_write(UC_ARM_REG_SP,0x7f008000); mu.reg_write(UC_ARM_REG_LR,STOP)
    mu.reg_write(UC_ARM_REG_R4,0x44444444); mu.reg_write(UC_ARM_REG_R7,0x77777777)
    mu.emu_start(CAVE,STOP,count=5000)
    assert mu.reg_read(UC_ARM_REG_R4)==0x44444444 and mu.reg_read(UC_ARM_REG_R7)==0x77777777 and mu.reg_read(UC_ARM_REG_SP)==0x7f008000
    return mu.reg_read(UC_ARM_REG_R0)
mu=None
print('fresh 912 (3.9V):', run(b'912 1 0', True))
print('fresh 960 (4.17V):', run(b'960 1 0\n', True))
print('fresh 870:', run(b'870 2 0', True))
print('empty level 4:', run(b'830 4 0', True))
print('open fails -> orig:', run(b'', True, fail_open=True))
print('garbage -> orig:', run(b'abc', True))
print('below table 700:', run(b'700 3 0', True), ' above 1200:', run(b'1200 1 0', True))
print('smoothing 912 then 880 x6:',[run(b'912 1 0',True)]+[run(b'880 2 0') for _ in range(6)])
print('noise +-3 around 900:',[run(b'900 1 0',True)]+[run(x) for x in (b'903 1 0',b'897 1 0',b'902 1 0',b'898 1 0',b'901 1 0')])
