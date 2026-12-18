from pathlib import Path
import gzip,hashlib
digest=hashlib.sha256(gzip.decompress(Path('stream.gz').read_bytes())).hexdigest()
s=Path('lean.sh').read_text().replace('export LD_LIBRARY_PATH=$PWD/$out:',f'''gzip -dc "$out/stream.gz" > "$out/libcomphelper.so" || exit 8
echo "{digest}  $out/libcomphelper.so" | sha256sum -c - || exit 8
export LD_LIBRARY_PATH=$PWD/$out:''').replace('mkdir -p "$out/profile/user"','''ldd "$p/live$1" | grep "$out/libcomphelper.so" || exit 8
mkdir -p "$out/profile/user"''')
Path('stream.sh').write_text(s)
Path('stream.py').write_text(Path('lean.py').read_text().replace('lean.sh','stream.sh').replace("'trace.gz']","'trace.gz','stream.gz']"))
