"""Resolve the private guest's growth events using matching code sections."""
from pathlib import Path
import re,hashlib,runpy,subprocess,sys
Elf=runpy.run_path('symbol-layout251.py')['Elf']
def digest(path):
    e=Elf(path.read_bytes())
    return str(e.sec['.text'][3])+' '+hashlib.sha256(e.bytes('.text')).hexdigest()
root=Path('/tmp/desktop251-local')
sources={'libsclo.so':root/'growth/calc-unstripped.so','libsofficeapp.so':root/'motif-builder251/libsofficeapp.so'}
sources['libicuuc.so.78']=Path('/tmp/icu251fixed')
sources['libicui18n.so.78']=Path('icu251/libicui18n.so.78')
if sys.argv[1]=='stage':
    for name in sources:
        print(name,digest(Path(sys.argv[2])/'libreoffice/program'/name))
    sys.exit()
tag=sys.argv[1]
manifest=Path(tag+'.code').read_text().splitlines()
if '--week' in sys.argv:
    sources['libicui18n.so.78']=Path('/tmp/week251/libicui18n.so.78')
if '--month' in sys.argv:
    sources['libsofficeapp.so']=root/'month251/libsofficeapp.so'
if '--face' in sys.argv:
    sources['libsofficeapp.so']=root/'face251/libsofficeapp.so'
for n,p in sources.items():
    assert n+' '+digest(p) in manifest,n
rows=[list(map(int,r.split())) for r in Path('../ss2-ui32',tag+'-strip-calc-test.txt').read_text().splitlines()[1:]]
events=[]
for line in Path(tag+'.events').read_text().splitlines():
    m=re.fullmatch(r'growth251 epoch=(\d+) bytes=(\d+) (.+)',line)
    if not m:continue
    t,size,frames=m.groups()
    t,size=int(t),int(size)
    events.append((t,size,frames.split()))
assert events,'no heap growth captured'
for t,size,frames in events:
    print(t-rows[0][0],size,frames[:5])
    if '--all' not in sys.argv and size<512*1024 and not any(f.startswith('libicu') for f in frames):continue
    print('nearby samples',[(r[0]-rows[0][0],r[3]) for r in rows if abs(r[0]-t)<=2])
    for frame in frames:
        n,_,pos=frame.partition('+')
        if n not in sources:
            print(' ',frame)
            continue
        result=subprocess.check_output(['sparc-sun-solaris2.7-addr2line','-e',sources[n],'-f','-C','0x'+pos],text=True)
        print(' ',frame,result.splitlines()[0])
