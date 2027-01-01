#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
set -euo pipefail
root=$1
tmp=$2
a="$root/work/lo-assembly"
runs="$root/work/lo-runs"
kit=${4:?sealed build kit}
bundle=${3:?verified providers}
r="$tmp/received"
export SST251_UI_SOURCE="$root/repos/libreoffice" SST251_ADAPTERS_ONLY=1
cd "$(dirname "$0")/../media251"
python3 -IB check-suite-stage251.py
cp -cR "$a/inputs508" "$tmp/inputs508"
ln -s "$a/inputs508.sha256" "$a/toolchain" "$runs/assembly/plain508" "$runs/assembly/build508" "$tmp/"
python3 -IB startup-batch251.py combined "$r/startup" "$tmp/inputs508" "$tmp/inputs" "$r/editors" "$r/panel"
python3 -IB suite-stage251.py "$kit" "$r" "$tmp/inputs" "$tmp/suite" "$runs/prngd-trial" "$bundle"
prog="$tmp/suite/final/tree/libreoffice/program"
python3 -IB check-provider-boundaries251.py "$prog"
python3 -IB check-service-bootstrap251.py "$prog"
python3 -IB ../ss2-16/check-provider-libraries251.py
python3 -IB - "$a/suite742" "$tmp/suite" "$kit" <<'PY'
from hashlib import sha256
from pathlib import Path
import runpy
import struct
import sys

audit = runpy.run_path('suite-stage251.py')['audit']
def files(pkg):
    audit['manifest'](pkg)
    return {name: h for h, name in [line.split('  ',1) for line in (pkg/'SHA256SUMS').read_text().splitlines()]}

# A desktop change also relocates direct calls in its clients. Keep a
# separate reviewed manifest per layout, omitting only the plugin already
# checked against the sealed receipt and versioned native ABI.
approved = {
    'e1bf0ead6af3a5630c6e23d88a219806ee8a5931540888959e3253a971bfcaec': {
        'plain': 'fce1fcd356f12cfa5d175f5d532754261585480b6982daf904581c746cefd289',
        'preclass': '58cfaa72a8f24e523d8a68a245c7a77d34206caadcb940cdb2c9250f992047a7',
        'shared': '7948559646094d63978ea0e038a6cf2ad1d9d959e63d87d0d6b5a20e0bb92349',
        'final': '8274235f7aecafb7cd973c7bb13cacb3b8ac9557ab310775bf15ce83844ab985',
    },
    '2612f4d3d7f4eb062fb5cf4e796a177067b6a52e199cc9495522bf3b20cbd0d2': {
        'plain': '7ffc9585fa1add481e72fd4c3e2ab6f172a11281ae0b44b49a6ed7482dfda74a',
        'preclass': 'bfad764cb68b2efbcafa9bf8594dcc593d209065851635cbe5b38a1e340a9069',
        'shared': 'e965cb1794ba8027b44d29c49acf338a25cd5a0339f779ffe55da1911fc9200e',
        'final': '247f775f61cba997994a546fdbbcc3e328b4e8b71ec6135d00a1aeba4a711781',
    },
    '940dc4fccc378451d2f47a01d09ba9e0989cecbdf381a3c36cdb00d823ed253b': {
        'plain': 'e20b423d35bd63a8a9fc168f7d95ad79cea299f4ce5d6166b4854e980f54bdb4',
        'preclass': 'ba5f48ca7f18d98a1d568adb1005891d921c49097311c54279aee068c91f2706',
        'shared': 'b3033becdc9e769e6b533d88b06e7df38e6ac26f1a121e01a15f1827eafd5537',
        'final': 'a2b8d32fa2afec1cebbca5802b49885e75575a8323f369be401c283eaafec683',
    },
}
elf = runpy.run_path('resident-stage251.py')['Elf']
kit = sha256((Path(sys.argv[3])/'SHA256SUMS').read_bytes()).hexdigest()
# Match the reviewed Writer mail merge handler in every package layout.
def desktop_identity(path):
    # A plugin import change can reorder the desktop lookup strings.
    # Retain all other bytes plus every indexed symbol's resolved spelling,
    # address, size, binding, visibility and section, in original order.
    data = bytearray(path.read_bytes())
    exe = runpy.run_path('resident-stage251.py')['Executable'](bytes(data))
    for section in ('.dynsym', '.dynstr'):
        offset, size = exe.sec[section][4:6]
        data[offset:offset+size] = bytes(size)
    result = sha256(data)
    for name, record in zip(exe.names, exe.sy, strict=True):
        result.update(name + b'\0')
        result.update(struct.pack('>IIBBH', *record[1:]))
    return result.hexdigest()

kit749 = '48b8c594bb9b3becf3876e8567689e9bca4b233e036f7c8531e8a595a4cefb2f'
approved[kit749] = {
    'plain': '86dc625fb5ce1581a8c6cadd86d4c9b8e016df6923cfed6cb7a87469821adc4c',
    'preclass': '424caeb38ce13044e4f5a451a716f6c11517966b1affe91ea9c35e40b8904d16',
    'shared': '16dce2585a42eec52a7de8e95fed1d287497178202242b1d260c0d9d7da62e7d',
    'final': '99932c4b415c41bceb12037420d800ef1757077ccd3a40e78278ea28e7234685',
}
kit750 = '13535f92141876d57a6ea45e63c72eddd54f73a2b9eb6a03bab93ec0ba18ca02'
approved[kit750] = {
    'plain': '56cf6525f8ac8da240cb7de2a94c424ab93bf8b47ce8216239c2443c83f6378f',
    'preclass': 'dd7c4898a08c5ab09a9dce590fbf5fba37fd90053ba5c4e7043ed2a2807b14c3',
    'shared': '95d399dabc8fd35f3de34029be5992b69ea108e3d686ec44dc417a7b9ac866f7',
    'final': 'cd07315725b511116d5548ac88289270459456d02c4d212d28d25604ffb16d48',
}
kit752 = '3cd2a226d346e57f326b71016d0df96790e5e8444250e6c0e3a809211d4ceb90'
# Only the separately verified native plugin may differ from 750.
approved[kit752] = dict(approved[kit750])
kit754 = '1defe195930aac4bb42f67fae412c40baa2fee10312114cca7560c24789dae54'
# Only the separately verified native plugin may differ from 752.
approved[kit754] = dict(approved[kit752])
kit756 = '7099521e6529d5ee63b6881c4c2c50427965ab2ba2813245f3dda760c95bbd57'
# Only the separately verified native plugin may differ from 754.
approved[kit756] = dict(approved[kit754])
kit757 = '038ee65da55bf3ade65c13860067363f3efd58d78ba156c9d69934ae47b86904'
# Only the separately verified native plugin may differ from 756.
approved[kit757] = dict(approved[kit756])
kit760 = '1aa840767c1fee72f6dc3e62c99b8a353be74646292d4acd233336bfb0624328'
# Only the separately verified native plugin may differ from 757.
approved[kit760] = dict(approved[kit757])
kit767 = '72325ba7ed4e16fb7be4f3f4e56ae6e265f949909d630f4cf10128ab423baea5'
approved[kit767] = {
    'plain': '6f2de10b004d9cebbacd70ebf76ad87aab8c6d21213fefb69115bd9bebc10225',
    'preclass': '585b651426e6c1bde8ab046a07d25594853d6f291a1257a6a86711769dd23b12',
    'shared': '50f08ade97d8155227c2aee5d69105ecff0632d0e114d787dfa26f4fbe010de8',
    'final': '33b8d5c6e5e3588e07614c8795c5d3d4c161ed02abbd74855f1b9f2d9dbb8b19',
}
kit771 = 'd1218c6874089f2ddacae226328f3b238084e99f66b9349722a197a86d286606'
approved[kit771] = {
    'plain': '14c1a3b8967c4395ad8ec224479dad9000cc843ac83d8ef9d28b9aa027c70591',
    'preclass': '77effbecc309760ae8595fc7f28ddae6f8698b69518d02475b5973bf133ced9b',
    'shared': '8f96810918330bf5935fad522c5777277c8e71b8b81f6584a5baee433a5416c5',
    'final': 'a44e113a64756b0ecd41583abbc7e6c92b84cbed917523d617faefa655570609',
}
writer_kits = {kit771, kit767, kit760, kit757, kit756, kit754, kit752, kit750, kit749,
               '2612f4d3d7f4eb062fb5cf4e796a177067b6a52e199cc9495522bf3b20cbd0d2',
               'e1bf0ead6af3a5630c6e23d88a219806ee8a5931540888959e3253a971bfcaec'}
writer = 'libreoffice/program/libswlo.so'
writer_code = ('d847f2eba857e57dd1f1666eaea107db2742df67745f8ec6c6a73ced70f1c391',
               'a3df2636114c79ff67ad762a7945142d2a78de2541bd5fd05bfcfcb9de258339')
if kit == kit771:
    # The edit-window clip guard adds 36 bytes to the raw Writer text.
    writer_code = (writer_code[0], 'bc0d6e6eb9d9c5981c0d37e4e9b800c0a197e6f77380009d8664cb1186249ad0')
comparison = {}
for tag in ('plain','preclass','shared','final'):
    old, new = [files(Path(p)/tag) for p in sys.argv[1:3]]
    changed = {k for k in old.keys() | new.keys() if old.get(k) != new.get(k)}
    plugin = 'libreoffice/program/libvclplug_genlo.so'
    if kit=='9b0b6af62eb3aa1c1c0c3111e0ad4f968138853939e65668d66404af5ef7e3d1':
        if changed != {plugin}:
            raise ValueError((tag, sorted(changed)))
        print(tag,len(new),'files, only native plugin changed')
        continue
    if old.keys()!=new.keys() or not {plugin,'libreoffice/program/soffice.bin'} <= changed:
        raise ValueError(('unexpected desktop inventory',tag,sorted(changed)))
    if kit in writer_kits and writer not in changed:
        raise ValueError(('missing Writer update',tag))
    rows = []
    for key in sorted(new):
        if key!=plugin:
            rows.append(f'{new[key]}  {key}\n')
        if key not in changed or key==plugin:
            continue
        if Path(key).parent!=Path('libreoffice/program'):
            raise ValueError(('unrelated resource change',tag,key))
        pair = [Path(p)/tag/'tree'/key for p in sys.argv[1:3]]
        if Path(key).name!='soffice.bin':
            before,after = (elf(file.read_bytes()) for file in pair)
            if kit in writer_kits and key==writer:
                if tuple(sha256(e.bytes('.text')).hexdigest() for e in (before,after))!=writer_code:
                    raise ValueError(('unexpected Writer code',tag))
            elif before.bytes('.text')!=after.bytes('.text'):
                raise ValueError(('changed code outside the UI build',tag,key))
        prior,current = [audit['Image'](file) for file in pair]
        for field in ('needed','defs','refs','weak_refs','soname'):
            if getattr(prior,field)!=getattr(current,field):
                raise ValueError(('changed package ABI',tag,key,field))
    if kit == kit749 and tag == 'final':
        identity = desktop_identity(Path(sys.argv[2])/tag/'tree/libreoffice/program/soffice.bin')
        if identity != '8c446d11599a97b2ced8e9ba16cc11c3259946ee3dcd1d31c1cbe66b2b54a599':
            raise ValueError(('desktop differs beyond 748 symbol spelling placement', identity))
    comparison[tag] = sha256(''.join(rows).encode()).hexdigest()
    print(tag,len(new),'files',len(changed),'changed',comparison[tag],flush=True)
if comparison and comparison!=approved.get(kit):
    raise ValueError('review all four desktop manifests before installation')
PY
