"""Offline checks for this checkpoint. No build inputs are fetched or executed."""
from pathlib import Path
import ast,hashlib,subprocess,sys
if sys.argv[1:] not in ([], ['--build-inputs']):
    raise SystemExit('Usage: verify-source.py [--build-inputs]')
full = bool(sys.argv[1:])
root=Path(__file__).resolve().parent
# The original recipe.sha256 belongs to the immutable build-recipe
# archive checked by verify-final.py. Verify the live source separately.
for folder,manifest in [('lo-replay','lo-replay/replay-source.sha256'),('lo-first','lo-full/recipe-baseline.sha256')]:
    count=0
    tarballs=set()
    for line in (root/manifest).read_text().splitlines():
        digest,name=line.split()
        f=root/folder/name
        if name.startswith('tarballs/'):
            tarballs.add(f)
        if not full and (name=='gbuild.tar' or name.startswith('tarballs/')):
            continue
        if f.is_symlink() or not f.is_file():
            raise SystemExit('Missing or indirect input '+str(f))
        if hashlib.sha256(f.read_bytes()).hexdigest()!=digest:
            raise SystemExit('Source digest mismatch for '+str(f))
        count+=1
    if full and tarballs:
        directory=root/folder/'tarballs'
        if directory.is_symlink() or set(directory.iterdir()) != tarballs:
            raise SystemExit('Unexpected contents in '+str(directory))
    print(folder,count,'matching inputs')
for f in root.rglob('*.py'):
    ast.parse(f.read_bytes(),str(f))
for f in root.rglob('*.sh'):
    subprocess.run(['bash','-n',str(f)],check=True)
print('Python and shell syntax checks passed')
