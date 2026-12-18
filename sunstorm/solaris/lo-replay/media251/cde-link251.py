import os
os.environ.update(SST251_LOCAL_CALLS='1',STRICT='1')
import desktop251 as d
n='libcuilo.so'
d.liblists[n]=d.m/'libcuilo.native'
out=d.root/'cde-only'
if d.link(n,out): raise RuntimeError((d.logs/n).read_text()[-1200:])
d.sp.run(['sparc-sun-solaris2.7-strip','--strip-unneeded','-o',d.m/'cde-cui.so',out/n],check=True)
