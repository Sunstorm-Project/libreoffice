import gzip,hashlib
from pathlib import Path
digest=hashlib.sha256(gzip.decompress(Path('vcl8.gz').read_bytes())).hexdigest()
s=Path('registry.sh').read_text().replace('export LD_LIBRARY_PATH=$PWD/$out:',f'''gzip -dc "$out/vcl8.gz" > "$out/libvcllo.so" || exit 8
echo "{digest}  $out/libvcllo.so" | sha256sum -c - || exit 8
export LD_LIBRARY_PATH=$PWD/$out:''').replace('mkdir -p "$out/profile/user"','''ldd "$p/live$1" | grep "$out/libvcllo.so" || exit 8
mkdir -p "$out/profile/user"''')
Path('vclrun.sh').write_text(s)
Path('vclrun.py').write_text(Path('xrun.py').read_text().replace('registry.sh','vclrun.sh').replace("'stream.gz',","'stream.gz','vcl8.gz',"))
