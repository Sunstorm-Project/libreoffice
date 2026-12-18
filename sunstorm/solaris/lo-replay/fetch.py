import hashlib,re,sys,subprocess,concurrent.futures
from pathlib import Path
root=Path(__file__).resolve().parent
v={}
for line in (root/'../lo-first/download.lst').read_text().splitlines():
 m=re.match(r'^(\w+)\s*:=\s*(\S+)',line)
 if m:v[m[1]]=re.sub(r'\$\((\w+)\)',lambda x:v.get(x[1],x[0]),m[2])
v.update(XRENDER_TARBALL='libXrender-0.9.7.tar.bz2',XRENDER_SHA256SUM='f9b46b93c9bc15d5745d193835ac9ba2a2b411878fad60c504bbb8f98492bbe6')
def get(key):
 name=v[key+('_TTF' if key=='OPENSYMBOL' else '_TARBALL')]
 assert re.fullmatch('[A-Za-z0-9.+_-]+',name)
 path=root/'downloads'/name
 url=('https://www.x.org/releases/individual/lib/' if key=='XRENDER' else 'https://dev-www.libreoffice.org/extern/' if key=='OPENSYMBOL' else 'https://dev-www.libreoffice.org/src/')+name
 f=path if path.exists() else path.with_suffix(path.suffix+'.part')
 if f!=path:subprocess.run(['curl','--proto','=https','--max-time','180','--retry','2','-fLsS',url,'-o',str(f)],check=True)
 if hashlib.sha256(f.read_bytes()).hexdigest()!=v[key+'_SHA256SUM']:raise ValueError(name)
 if path!=f:f.rename(path)
 print(name,'verified',flush=True)
with concurrent.futures.ThreadPoolExecutor(3) as pool:list(pool.map(get,sys.argv[1:]))
