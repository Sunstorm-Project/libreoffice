"""Make private Solaris install media or check the stopped UFS installation."""
import argparse
from hashlib import sha256
import os
import runpy
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory


def digest(f):
    h = sha256()
    for buf in iter(lambda:f.read(131072),b''):
        h.update(buf)
    return h.hexdigest()


def inventory(package):
    tree = package/'tree'
    expected = {}
    for line in (package/'SHA256SUMS').read_text().splitlines():
        h,name = line.split('  ',1)
        rel = Path(name)
        if rel.is_absolute() or '..' in rel.parts or str(rel)!=name or name in expected:
            raise ValueError(name)
        p = tree/rel
        with p.open('rb') as f:
            if digest(f)!=h:
                raise ValueError(name)
        expected[name] = h,p.stat().st_size,bool(p.stat().st_mode&0o100)
    files = set()
    for p in tree.rglob('*'):
        if p.is_symlink() or not (p.is_dir() or p.is_file()):
            raise ValueError(p)
        if p.is_file():
            files.add(str(p.relative_to(tree)))
    if not expected or files!=expected.keys():
        raise ValueError(files^expected.keys())
    return expected


def verify(expected, actual):
    if expected!=actual:
        different = [n for n in expected.keys() & actual.keys() if expected[n]!=actual[n]]
        raise ValueError(('missing',sorted(expected.keys()-actual.keys())[:5],
                          'extra',sorted(actual.keys()-expected.keys())[:5],
                          'changed',sorted(different)[:5]))
    print(len(actual),'files verified, including owner execute bits')


def iso(package,target,expected):
    target=target.absolute()
    with TemporaryDirectory(dir=target.parent) as tmp:
        folder=Path(tmp)
        # Keep the private bootstrap outside the installed UFS tree.
        script=runpy.run_path(str(Path(__file__).with_name('install-ufs251.py')))['media_script']()
        (folder/'setup.sh').write_bytes(script)
        # The USTAR member preserves names and modes on HSFS.
        with tarfile.open(folder/'office.tar','w',format=tarfile.USTAR_FORMAT) as archive:
            archive.add(package/'tree',arcname='lo37')
        image=folder/'suite.iso'
        subprocess.run(['bsdtar','-cf',image,'--format','iso9660','office.tar','setup.sh'],
                       cwd=folder,env=dict(os.environ,COPYFILE_DISABLE='1'),check=True)
        if subprocess.check_output(['bsdtar','-xOf',image,'setup.sh'])!=script:
            raise ValueError('setup program differs from verified actions')
        seen={}
        with subprocess.Popen(['bsdtar','-xOf',image,'office.tar'],stdout=subprocess.PIPE) as proc:
            with tarfile.open(fileobj=proc.stdout,mode='r|') as archive:
                for item in archive:
                    if item.isdir():
                        continue
                    name=str(Path(item.name).relative_to('lo37'))
                    if not item.isfile() or name in seen:
                        raise ValueError(item.name)
                    with archive.extractfile(item) as f:
                        seen[name]=digest(f),item.size,bool(item.mode&0o100)
            while proc.stdout.read(131072):
                pass
            if proc.wait():
                raise ValueError('ISO read failed')
        verify(expected,seen)
        os.link(image,target)


def installed(image,expected):
    data=subprocess.check_output([sys.executable,Path(__file__).with_name('ufs-map251.py'),
                                  image,'--inventory','--qcow2'],text=True,
                                 env=dict(os.environ,SST251_UFS_PREFIX='/export/home/lo37/'))
    actual={}
    for line in data.splitlines():
        h,size,mode,name=line.split('\t',3)
        if name in actual:
            raise ValueError(name)
        actual[name]=h,int(size),bool(int(mode,8)&0o100)
    verify(expected,actual)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('package',type=Path)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--iso',type=Path)
    mode.add_argument('--installed',type=Path)
    args=p.parse_args()
    expected=inventory(args.package)
    if args.iso:
        iso(args.package,args.iso,expected)
    else:
        installed(args.installed,expected)
