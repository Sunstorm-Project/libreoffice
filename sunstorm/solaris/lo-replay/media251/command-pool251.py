# SPDX-License-Identifier: MPL-2.0
"""Keep the 508 string order while upgrading the Motif form, popup and toolbar entry points."""
from hashlib import sha256
from pathlib import Path
import sys

previous = 'efafdfa6b85ee4e61bf7823072fc721cb5f2fc4350472cd745974389e1777f04'
current = '63e2bb31f8779290396a5513c6a0f8bcecc16186bf403725a5a75a1f0f032e83'


def upgrade(blob):
    if sha256(blob).hexdigest()!=previous:
        raise ValueError('unexpected 508 command pool')
    for stem, old, new in ((b'form',31,33),(b'begin_form',31,33),(b'popup',5,6),(b'ui',2,3)):
        prefix = b'sst251_'+stem+b'_v'
        before, after = (prefix+str(v).encode()+b'\0' for v in (old,new))
        if blob.count(before)!=1 or after in blob or len(before)!=len(after):
            raise ValueError('ambiguous Motif command name')
        blob=blob.replace(before,after)
    message = b'missing sst251_ui_v2\n\0'
    if blob.count(message)!=1:
        raise ValueError('ambiguous toolbar diagnostic')
    blob = blob.replace(message,b'missing sst251_ui_v3\n\0')
    if sha256(blob).hexdigest()!=current:
        raise ValueError('wrong Motif command pool')
    return blob


def verify(old, new, seed):
    blob=seed.read_bytes()
    updated=upgrade(blob)
    original=old.read_bytes()
    if original.count(blob)!=1 or original.replace(blob,updated)!=new.read_bytes():
        raise ValueError('unexpected bytes outside the reviewed Motif command names')


if __name__=='__main__':
    verify(*(Path(p) for p in sys.argv[1:]))
