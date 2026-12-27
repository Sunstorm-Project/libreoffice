# SPDX-License-Identifier: MPL-2.0
"""Keep the XML table styles and the profile directory, skip the obsolete binary seed."""
from hashlib import sha256
from pathlib import Path

root = Path('libreoffice')
legacy = root/'presets/config/autotbl.fmt'
styles = {
    root/'share/calc/tablestyles.xml':'ffc8998f06487af4d608b08fdbbc868b4cc3f4afd5ac1683035776de074891c4',
    root/'share/svx/tablestyles.xml':'0b3816d5e3dfee5fbc5daf57f35290bb34c0c52b428b2a2c37a7844d448cebcd',
}
original = '713229151490c66f043cb4865147c97458b4f33e4eb5f2bb4133c58cbe77041e'


def select(files):
    for key,value in {legacy:original, **styles}.items():
        if key not in files or sha256(files[key].read_bytes()).hexdigest()!=value:
            raise ValueError(('review table style resources',key))
    del files[legacy]


def verify(tree,paths):
    # Inspect the final linked payload, including optional libraries. Require
    # both SvxAutoFormat::Load path literals and the two reviewed data files.
    if legacy in paths or (tree/legacy).exists():
        raise ValueError('legacy table seed still present')
    missing = set()
    for key,value in styles.items():
        if paths.get(key)!=value or sha256((tree/key).read_bytes()).hexdigest()!=value:
            raise ValueError(('missing table styles',key))
        missing.add('/'+str(key.relative_to(root/'share')))
    for rel in paths:
        if root/'program' not in rel.parents and root/'share' not in rel.parents:
            continue
        data = (tree/rel).read_bytes().lower()
        for encoding in ('ascii','utf-16be','utf-16le'):
            if 'autotbl'.encode(encoding) in data:
                raise ValueError(('review legacy table reader',rel))
            if rel==root/'program/soffice.bin':
                missing = {key for key in missing if key.encode(encoding) not in data}
    if missing:
        raise ValueError(('review table style loader',sorted(missing)))
    # UserInstall copies directories recursively. Preserve the config
    # directory even when this was its last file.
    (tree/legacy.parent).mkdir(parents=True,exist_ok=True)
