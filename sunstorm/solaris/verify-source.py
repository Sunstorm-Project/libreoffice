"""Offline checks for this checkpoint. No build inputs are fetched or executed."""
from pathlib import Path
import ast,hashlib,subprocess
root=Path(__file__).resolve().parent
for folder,manifest in [('lo-replay','lo-replay/recipe.sha256'),('lo-first','lo-full/recipe-baseline.sha256')]:
    count=0
    for line in (root/manifest).read_text().splitlines():
        digest,name=line.split()
        f=root/folder/name
        if name=='gbuild.tar' or name.startswith('tarballs/'):
            continue
        if hashlib.sha256(f.read_bytes()).hexdigest()!=digest:
            raise SystemExit('Source digest mismatch for '+str(f))
        count+=1
    print(folder,count,'matching inputs')
for f in root.rglob('*.py'):
    ast.parse(f.read_bytes(),str(f))
for f in root.rglob('*.sh'):
    subprocess.run(['bash','-n',str(f)],check=True)
print('Python and shell syntax checks passed')
