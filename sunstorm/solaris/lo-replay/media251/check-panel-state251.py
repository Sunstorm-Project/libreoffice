"""Compare control and staged UI defaults and check the deferred key boundary."""
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

rules = runpy.run_path(str(Path(__file__).with_name('panel-state251.py')))


def check(control, staged):
    files = rules['plan'](control)
    if {p.name for p in staged.glob('*.panels251')} != {p.name for p in files.values()}:
        raise ValueError('unmatched window state inventory')
    count = 0
    for src, target in files.items():
        dst = staged/target.name
        if (staged/src.name).exists() or dst.read_bytes() != src.read_bytes():
            raise ValueError(('changed defaults', src))
        count += len(rules['validate'](dst))
    with TemporaryDirectory() as tmp:
        example = Path(tmp)/'WriterWindowState.lazy'
        data = (control/example.name).read_bytes()
        for original, replacement in [(b'toolbar/', b'statusbar/'), (b'"replace"', b'"fuse"'),
                                      (b'UIElements', b'Other')]:
            if original not in data:
                raise ValueError(original)
            example.write_bytes(data.replace(original, replacement, 1))
            try:
                rules['validate'](example)
            except ValueError:
                continue
            raise ValueError(('unsafe deferral', replacement))
    print(len(files), 'unchanged panel files,', count, 'toolbar and popup keys')


if __name__ == '__main__':
    check(*map(Path, sys.argv[1:]))
