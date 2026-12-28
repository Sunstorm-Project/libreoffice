"""Create separate SS2 diagnostic media. The source stage stays immutable."""
import argparse
import hashlib
from pathlib import Path
import runpy
import shutil

media = runpy.run_path(str(Path(__file__).with_name('package-ufs251.py')))


def stage(package, helper, dest, strings=None):
    manifest = media['inventory'](package)
    original = package/'tree'/'office-run.sh'
    launch = original.read_text()
    command = '"$base/soffice.bin" "-env:UserInstallation=file://$state/profile" '
    flags = '"$@"' if 'SST251_RECOVERY_MODE' in launch else '--norestore --nologo'
    prefix = command + flags + ' "$target" >log 2>&1 &'
    marker = bytes.fromhex('0314d4d582106000c222000081c3e00801000000')
    binary = helper.read_bytes()
    if (binary[:6] != b'\x7fELF\x01\x02' or binary[16:20] != b'\0\3\0\2' or
            binary.count(marker) != 1 or 'heap251.so' in manifest or
            launch.count(prefix) != 1 or 'LD_PRELOAD' in launch):
        raise ValueError('invalid SPARC helper or unexpected launcher')
    sal = 'pipewake/libuno_sal.so.3'
    if (b'sst_string_event251' in binary) != (strings is not None):
        raise ValueError('string helper and SAL must be supplied together')
    if strings is not None:
        if (manifest[sal][0] != '15096c18164d9230ffcd04fd65ee467fe63718b150e099918a6d05a8142e372b'
                or hashlib.sha256(binary).hexdigest() != '91029d1bb2e5165de82739dab6b67d0778df98f6c841fb6d16eb6b94a4152cab'
                or hashlib.sha256(strings.read_bytes()).hexdigest() != 'e5cc5fece1db4e643db74b65f951dafa872b2e178d3f735ff967e1ea88c6ee36'
                or 'export PIPE251=1 ' not in launch):
            raise ValueError('review the matched private string probe and SS2 library')
    launch = launch.replace(prefix, 'LD_PRELOAD=/mnt/heap251.so ' + prefix)
    launch += "\ngrep '^heapmap251 ' log >/dev/cua/a\ngrep '^heapmap251 end$' log >/dev/null\n"
    dest.mkdir()
    tree = dest/'tree'
    shutil.copytree(package/'tree', tree)
    (tree/'office-run.sh').write_text(launch)
    shutil.copyfile(helper, tree/'heap251.so')
    (tree/'heap251.so').chmod(0o755)
    digest = {k: v[0] for k, v in manifest.items()}
    if strings is not None:
        shutil.copyfile(strings, tree/sal)
        digest[sal] = hashlib.sha256((tree/sal).read_bytes()).hexdigest()
    for file in ('office-run.sh', 'heap251.so'):
        digest[file] = hashlib.sha256((tree/file).read_bytes()).hexdigest()
    (dest/'SHA256SUMS').write_text(''.join(f'{digest[k]}  {k}\n' for k in sorted(digest)))
    media['inventory'](dest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('package', 'helper', 'dest'):
        parser.add_argument(arg, type=Path)
    parser.add_argument('--strings', type=Path, help='Private diagnostic SAL paired with string helper')
    opts = parser.parse_args()
    stage(opts.package, opts.helper, opts.dest, opts.strings)
