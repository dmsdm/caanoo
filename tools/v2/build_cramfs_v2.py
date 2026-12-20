import sys,os,stat; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from cramfs_tree import read_image,build_image,find,Node
src,dst,ko,menu,icons=sys.argv[1:6]
root,hdr=read_image(src)
m=find(root,'/lib/modules/2.6.24/kernel/drivers/i2c/chips/ad7993.ko'); m.data=open(ko,'rb').read()
g=find(root,'/usr/gp2x/gp2xmenu'); g.data=open(menu,'rb').read()
d=find(root,'/usr/gp2x/imgcommon'); tmpl=find(root,'/usr/gp2x/imgcommon/battery_1.png')
names={c.name for c in d.children}
for f in sorted(os.listdir(icons)):
    nm=f.encode(); assert nm not in names
    d.children.append(Node(nm,tmpl.mode,tmpl.uid,tmpl.gid,0,open(os.path.join(icons,f),'rb').read()))
img=build_image(root,hdr)
open(dst,'wb').write(img)
print('size',len(img),'sum',sum(img)&0xffff)
