/* Battery percent for gp2xmenu (Caanoo fw 1.0.6). Placed in a code cave, called instead of 0x10a24.
   Returns 4 when the kernel says EMPTY (keeps the original empty icon/warning),
   otherwise 100+percent (1..100) -> image /usr/gp2x/imgcommon/battery_101..200.png.
   Falls back to the original routine if the sysfs file can't be read. */
typedef int (*orig_fn)(void *);
#define ORIG ((orig_fn)0x10a24)
/* state lives in a few bytes appended to .bss */
struct st { int inited; int avg16; int shown; };
#define S ((volatile struct st *)STATE_ADDR)

static inline int sys3(int n, int a, int b, int c){
    register int r0 asm("r0")=a; register int r1 asm("r1")=b; register int r2 asm("r2")=c; register int r7 asm("r7")=n;
    asm volatile("svc 0" : "+r"(r0) : "r"(r1),"r"(r2),"r"(r7) : "memory","cc");
    return r0;
}
/* ADC -> percent, index adc-800, clamp. generated table */
static const unsigned char T[] = { TABLE };
#define TMIN 800
#define TLEN ((int)sizeof(T))

int batt_percent(void *arg){
    char buf[32];
    static const char path[]="/sys/class/misc/pollux_batt/battary_val";
    int fd=sys3(5,(int)path,0,0);           /* open O_RDONLY */
    if(fd<0) return ORIG(arg);
    int n=sys3(3,fd,(int)buf,sizeof(buf)-1); /* read */
    sys3(6,fd,0,0);                          /* close */
    if(n<=0) return ORIG(arg);
    buf[n]=0;
    int i=0,adc=0,lvl=0;
    while(i<n && buf[i]==' ') i++;
    if(buf[i]<'0'||buf[i]>'9') return ORIG(arg);
    while(buf[i]>='0'&&buf[i]<='9') adc=adc*10+(buf[i++]-'0');
    while(buf[i]==' ') i++;
    while(buf[i]>='0'&&buf[i]<='9') lvl=lvl*10+(buf[i++]-'0');
    if(lvl==4) return 4;                     /* kernel: EMPTY */
    int k=adc-TMIN; if(k<0)k=0; if(k>=TLEN)k=TLEN-1;
    int pct=T[k];
    if(!S->inited){ S->inited=1; S->avg16=pct<<4; S->shown=pct; }
    else{
        S->avg16 += ((pct<<4) - S->avg16) >> 2;   /* EMA, alpha 1/4 */
        int cur=(S->avg16+8)>>4;
        int d=cur-S->shown; if(d<0)d=-d;
        if(d>=2 || (cur>=100) || (cur<=1)) S->shown=cur;
    }
    int v=S->shown; if(v<1)v=1; if(v>100)v=100;
    return 100+v;
}
