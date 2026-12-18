"""Set the phase bit for execution after the named driver checkpoint."""
from pathlib import Path
import sys

vm = Path(sys.argv[1])
tag = sys.argv[2]
n = 0
if not tag.endswith('-exit'):
    tags = vm/'tags52'
    n = 1 + len(tags.read_text().splitlines()) if tags.exists() else 1
    if n >= 32:
        raise ValueError('phase mask exhausted')
    with tags.open('a') as f:
        print(n, tag, file=f)
with (vm/'phase52').open('r+b') as f:
    f.write(bytes([n]))
