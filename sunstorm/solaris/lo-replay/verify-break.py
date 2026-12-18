"""Verify the SPARC byte order of all eight compiled RBBI rule sets and the ICU application index."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/'program/libi18npoollo.so'
data=p.read_bytes()
for kind,want in [(b'Brk ',8),(b'ToCP',1)]:
 count=data.count(bytes.fromhex('0020da270014000001000200')+kind)
 if count!=want:raise SystemExit(f'{kind!r} expected {want} big endian records, got {count}')
print('Verified eight big-endian ICU rule sets and the LibreOffice index')
