"""Assemble the complete registry replacement for the fixed SS2 replay."""
from argparse import ArgumentParser
from pathlib import Path
import runpy
import shutil
import tempfile

here = Path(__file__).resolve().parent
name = 'libconfigmgrlo.so'


def package(office, build, dest):
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(dest)
    control = (build/'control'/name).read_bytes()
    candidate = build/'candidate'/name
    if not control or control != (office/'program'/name).read_bytes():
        raise ValueError('installed configmgr differs from branch control')
    if candidate.read_bytes() == control or not candidate.stat().st_size:
        raise ValueError('missing configuration changes')
    source = office/'share/registry'
    if source.resolve() in dest.resolve().parents:
        raise ValueError('output inside source registry')
    with tempfile.TemporaryDirectory(dir=dest.parent) as scratch:
        result = Path(scratch)/'libreoffice'
        registry = result/'share/registry'
        runpy.run_path(str(here/'component-trees251.py'))['stage'](source, registry)
        runpy.run_path(str(here/'formats251.py'))['compact'](registry)
        (result/'program').mkdir()
        shutil.copyfile(candidate, result/'program'/name)
        (result/'program'/name).chmod(0o755)
        result.rename(dest)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    for arg in ('office', 'build', 'dest'):
        parser.add_argument(arg, type=Path)
    package(**vars(parser.parse_args()))
