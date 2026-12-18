import os
os.environ.update(SST251_LOCAL_CALLS='1',STRICT='1')
import desktop251 as desk
name='libvclplug_genlo.so'
d=desk.root/'native-plugin'
d.mkdir(exist_ok=True)
desk.liblists[name]=desk.m/'native-gen.list'
desk.deps[:0]=['/opt/sysroot-build/usr/dt/lib/libXm.so.3','-lXt','-lX11']
if desk.link(name, d):
    print((desk.logs/name).read_text()[-1500:])
    raise SystemExit(1)
desk.sp.run(['sparc-sun-solaris2.7-strip','--strip-unneeded','-o',desk.m/'native-gen.so',d/name],check=True)
