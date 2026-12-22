# SPDX-License-Identifier: MPL-2.0
"""Check launch phase boundaries, load bases, ambiguous matches and attribution."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import runpy
import struct
from tempfile import TemporaryDirectory

ops = runpy.run_path(str(Path(__file__).with_name('launch-coverage251.py')))
hash_block = ops['trace']['fingerprint']
require = ops['require']


def reject(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise ValueError('unexpected success')


def check(folder):
    manifest = folder/'SHA256SUMS'
    blockmap = folder/'ufs.tsv'
    manifest.write_bytes(b'package manifest')
    blockmap.write_bytes(b'file offsets')
    (folder/'test-mode.txt').write_text('ram_MiB=16\ndisk_bytes_per_second=4194304\n')
    (folder/'provenance.txt').write_text(''.join(
        sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in (manifest, blockmap)))
    ops['identity'](folder, manifest, 16, blockmap)
    reject(ops['identity'], folder, manifest, 64)
    blockmap.write_bytes(b'different map')
    reject(ops['identity'], folder, manifest, 16, blockmap)
    manifest.write_bytes(b'different package')
    reject(ops['identity'], folder, manifest, 16)
    page = ops['page']
    tags = [f'{i} {s}\n' for i, s in enumerate(ops['tags'], 1)]
    require(list(ops['bits'].values()) == [1 << n for n in (1, 9, 11, 20, 23, 30)],
            'launch mask changed')
    path = folder/'tags52'
    path.write_text(''.join(tags[:-1]))
    reject(ops['events'], folder)
    path.write_text(''.join(tags))
    source = folder/'blocks52'
    source.write_text('end 0 1\n')
    reject(ops['events'], folder)
    text = bytes(range(32))*128
    body = b''.join(bytes([n])*16+text[16:] for n in range(8))
    address, origin = 8192, 1 << 24
    lines = []
    for i in range(8):
        pc = origin+address+i*page
        digest = hash_block(body[i*page:i*page+16])
        lines.append(f'{pc:x} 16 {digest:x} {digest:x} 1 3\n')
    source.write_text(''.join(lines)+'end 8 0\n')
    rows, probes = ops['events'](folder)
    require(ops['bases'](address, body, probes) == [origin], 'base missing')
    require(not ops['bases'](address, body+body[:page], probes), 'ambiguous prefix')
    require(not ops['bases'](address, body[:-page], probes), 'weak base')
    stream = rows[origin >> 20]
    for pos in (16, 20, 24, 28, 28, 28):
        stream.extend(struct.pack('>IIQI', origin+address+pos, 16,
                                  hash_block(body[pos:pos+16]), 2))
    stream.extend(struct.pack('>IIQI', origin+address+64, 4, hash_block(body[64:68]), 512))
    stream.extend(struct.pack('>IIQI', origin+address+128, 16, 0, 512))
    strong, short, entries = ops['matches'](rows, [origin], address, 0, body)
    require(strong == {i: 2 for i in range(8)} and short == {0: 512}
            and entries[2, 0].bit_count() == 5, 'block matching')
    ambiguous = ops['matches'](rows, [origin-page, origin], address, 0, body)
    require(ambiguous[2][2, 0].bit_count() == 1 and not ambiguous[1], 'ambiguous position')
    strong[5] |= 512
    entries[512, 5] = 1
    pages = Counter({(2, 0): 1, (2, 1): 2, (512, 0): 3,
                     (512, 4): 4, (512, 7): 5, (512, 10): 6, (2048, 5): 7})
    require(ops['classify'](pages, strong, short, entries) ==
            dict(more=1, few=2, short=3, partner=4, elsewhere=5, other=6, unlocated=7),
            'page evidence')
    counts = {('calc', 'open', 3584): 1536, ('writer', 'open', 3584): 512,
              ('draw', 'reopen', 4096): 2048}
    require(ops['overlap'](counts, 4048, 60) == {(2, 0): 96, (1 << 30, 1): 36},
            'text boundaries or first reads')
    reject(ops['overlap'], {('calc', 'open', 0): 513}, 0, 1024)
    print('Launch, mask, support, ambiguity and sector checks passed')


if __name__ == '__main__':
    with TemporaryDirectory() as folder:
        check(Path(folder))
