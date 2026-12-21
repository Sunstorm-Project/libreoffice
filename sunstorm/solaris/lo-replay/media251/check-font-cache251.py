"""Exercise target cache traversal against private host directories."""
from pathlib import Path
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time

src = Path(__file__).with_name('font-cache251.c').read_text()
tree = Path(sys.argv[1])
config = (tree/'fonts.conf').read_text()
assert config.index('/var/lo37-fc') < config.index('~/.cache/fontconfig')
fonts = sorted((tree/'libreoffice/share/fonts/truetype').glob('Liberation*.ttf'))
assert len(fonts) == 12
installed = len(sys.argv) == 3
env = dict(os.environ)
if installed:
    import re
    folder = Path(sys.argv[2]).resolve(strict=True)
    fc = folder/'candidate/libfontconfig-lo.so.1.16.1'
    rules = folder/'rules/libsstfontrules.so'
    if not fc.is_file() or not rules.is_file():
        raise ValueError('missing private host libraries')
    env.update(SST251_UI_TRACE='1', LD_LIBRARY_PATH=str(fc.parent)+':'+str(rules.parent))
    flags = ['-I'+str(folder/'hostfont'), str(fc)]
elif len(sys.argv) == 2:
    flags = shlex.split(subprocess.check_output(
        ['pkg-config','--cflags','--libs','fontconfig'],text=True))
else:
    raise ValueError('expected staged tree and optional native font test directory')
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    bundled = root/'libreoffice/share/fonts/truetype'
    system = root/'openwin/Type1/outline'
    cache = root/'fonts-cache'
    for p in (bundled,system,cache):
        p.mkdir(parents=True)
    for font in fonts:
        shutil.copyfile(font,bundled/font.name)
    shutil.copyfile(fonts[0],system/fonts[0].name)
    def redirect(s):
        return s.replace('/var/lo37-fc',str(cache)).replace('/mnt/',str(root)+'/').replace(
            '/usr/openwin/lib/X11/fonts/',str(root)+'/openwin/')
    (root/'fonts.conf').write_text(redirect(config))
    exe = root/'probe'
    subprocess.run(['cc','-Wall','-Wextra','-Werror','-x','c','-','-x','none',*flags,'-o',exe],
                   input=redirect(src),text=True,check=True)
    def run(mode,status=0):
        result = subprocess.run([exe,mode],text=True,capture_output=True,
                                env=dict(env,HOME=str(root),FONTCONFIG_PATH=str(root)))
        if result.returncode != status:
            raise RuntimeError((mode,result.returncode,result.stdout,result.stderr))
        if installed and mode == 'verify' and status == 0:
            events = re.findall(r'^fontmap251 (mapped|read) ([0-9]+)$', result.stderr, re.M)
            if (len(events) != 3 or not any(m == 'mapped' for m,_ in events) or
                    any(m != ('mapped' if int(n) >= 1024 else 'read') for m,n in events)):
                raise ValueError(result.stderr)
            print('verified font cache ownership',events)
        return result.stdout.splitlines()
    run('verify',10)
    old = run('build')
    assert old[-1]=='cache251 build 3 13 12',old
    cached = {p:p.stat().st_mtime_ns for p in cache.iterdir()}
    for _ in range(2):
        assert run('verify')[:-1]==old[:-1]
    assert cached=={p:p.stat().st_mtime_ns for p in cache.iterdir()}
    # Even filesystems with second-resolution timestamps must invalidate.
    time.sleep(1.1)
    shutil.copyfile(fonts[1],system/fonts[1].name)
    run('verify',10)
    assert run('build')[-1]=='cache251 build 3 14 12'
    assert run('verify')[-1]=='cache251 verify 3 14 12'
    print('Cold setup, missing and stale caches, two warm checks and a new font passed')
