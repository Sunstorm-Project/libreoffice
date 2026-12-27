"""Compile the active toolbar's packaged Colibre PNGs to indexed X pixel data."""
from pathlib import Path
from PIL import Image
import io,json,sys,zipfile
theme=zipfile.ZipFile(Path(sys.argv[1])/'share/config/images_colibre.zip')
links=dict(r.split() for r in theme.read('links.txt').decode().splitlines() if r.startswith('cmd/') and len(r.split())==2)
def resolve(cmd):
    path='cmd/sc_'+cmd[5:].lower()+'.png'
    visited=set()
    while path in links:
        assert path not in visited
        visited.add(path)
        path=links[path]
    return path if path in theme.namelist() else None
data=json.load(open('toolbar251.json'))
paths={cmd:resolve(cmd) for bars in data.values() for groups in bars.values() for group in groups for cmd in group}
missing=[cmd for cmd,path in paths.items() if not path]
if missing:
    raise ValueError(('missing toolbar images',missing))
names=sorted(set(paths.values()))
images=[]
for name in names:
    im=Image.open(io.BytesIO(theme.read(name))).convert('RGBA')
    assert im.size==(16,16),name
    images.append(list(im.get_flattened_data() if hasattr(im,"get_flattened_data") else im.getdata()))
sheet=Image.new('RGB',(16,len(names)*16))
sheet.putdata([(r,g,b) if a>=96 else (255,255,255) for im in images for r,g,b,a in im])
indexed=sheet.quantize(15,dither=Image.Dither.NONE)
colors=indexed.getpalette()[:45]
assert indexed.getextrema()[1]<15
out=['/* Generated from the packaged LibreOffice Colibre theme. */',
     'static const unsigned char rgb251[15][3]={'+','.join('{%d,%d,%d}'%tuple(colors[i:i+3]) for i in range(0,45,3))+'};',
     'static const unsigned char bits251[][128]={']
for i,im in enumerate(images):
    pixels=[indexed.getpixel((j%16,i*16+j//16))+1 if p[3]>=96 else 0 for j,p in enumerate(im)]
    out.append('{'+','.join(str(16*a+b) for a,b in zip(pixels[::2],pixels[1::2]))+'},')
out.append('};')
Path('icons251.h').write_text('\n'.join(out)+'\n')
h=Path('toolbar251.hxx')
s=h.read_text().replace('int boundary;','int boundary; int icon;').replace('{nullptr,nullptr,0}', '{nullptr,nullptr,0,-1}')
for cmd,path in paths.items():
    s='\n'.join(line[:-2]+','+str(names.index(path))+'},' if line.startswith('{'+json.dumps(cmd)+',') else line for line in s.split('\n'))
h.write_text(s)
print(len(names),'unique pixmaps',len(names)*128,'packed bytes')
for module,bars in data.items():
    commands=[cmd for groups in bars.values() for group in groups for cmd in group]
    print(module,sum(bool(paths[cmd]) for cmd in commands),'of',len(commands))
