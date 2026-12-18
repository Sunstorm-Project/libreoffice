"""Set target machine and restrict cross pkg-config to LibreOffice and OpenWindows."""
from pathlib import Path
import re
pc=Path('/tmp/lo-x11-pc')
pc.mkdir(exist_ok=True)
for p in Path('/opt/sysroot-build/opt/sst/lib/pkgconfig').glob('*.pc'):
 s=p.read_text().replace('prefix=/','prefix=/opt/sysroot-build/').replace(' -R${libdir}', '')
 (pc/p.name).write_text(s)
for name in ('cairo','pixman'):
 p=Path('/src/external/cairo/ExternalProject_'+name+'.mk')
 s=p.read_text()
 if "system = 'sunos'" in s: continue
 for key,val in [('system','sunos'),('cpu_family','sparc'),('cpu','sparc')]:
  s,n=re.subn('^'+key+' = .*$',key+" = '"+val+"'",s,flags=re.M)
  assert n==1
 s=s.replace('c_ld = [$(cross_ld)]',"pkg-config = '/usr/bin/pkg-config'").replace('cpp_ld = [$(cross_ld)]','')
 s=s.replace("endian = '$(ENDIANNESS)'","""endian = 'big'
[properties]
pkg_config_libdir = '/tmp/lo-x11-pc'
[built-in options]
c_args = ['-mcpu=v7', '-mtune=cypress', '-Os', '-D__EXTENSIONS__', '-D_REENTRANT', '-Wno-error=implicit-int']
c_link_args = ['-mcpu=v7', '-Wl,-rpath-link,/opt/sysroot-build/usr/openwin/lib']""")
 s=s.replace('-Dxlib=enabled -Dxcb=enabled','-Dxlib=enabled -Dxcb=disabled')
 s=s.replace('$(MESON) compile -C builddir','$(MESON) compile -j 3 -C builddir')
 s=s.replace('$(MESON) setup','PKG_CONFIG_SYSROOT_DIR= PKG_CONFIG_LIBDIR=/tmp/lo-x11-pc $(MESON) setup')
 p.write_text(s)
