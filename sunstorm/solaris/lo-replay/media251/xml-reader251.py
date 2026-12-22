# SPDX-License-Identifier: MPL-2.0
"""Build the paired XML reader objects using the configured Solaris recipes."""
from pathlib import Path
import runpy
import subprocess
import sys

here = Path(__file__).resolve().parent
units = ('span', 'xmlreader')


def generate(src, dest):
    dest.mkdir()
    for name, before, after in [
        ('xmlreader', '''                val = o3tl::convertToHex<sal_uInt32>(*position);
                if (val >= 16)
                    break;''', '''                auto digit = o3tl::convertToHex<sal_uInt32>(*position);
                if (digit >= 16)
                    break;
                val = 16 * val + digit;'''),
        ('span', '''        throw css::uno::RuntimeException(
            u"cannot convert from UTF-8"_ustr);''', '''        // A failed conversion can still return an owned prefix.
        if (s != nullptr)
            rtl_uString_release(s);
        throw css::uno::RuntimeException(
            u"cannot convert from UTF-8"_ustr);''')]:
        source = src/'xmlreader/source'/(name+'.cxx')
        text = source.read_text()
        if text.count(before) != 1:
            raise ValueError('review XML reader upstream changes in '+name)
        (dest/source.name).write_text(text.replace(before, after))


def build(src, root, dest):
    generate(src, dest)
    stems = {'xmlreader/source/'+unit for unit in units}
    recipes = runpy.run_path(str(here/'desktop-objects251.py'))['recipes']
    commands = recipes(stems, src, root, dest/'commands', ['xmlreader'])
    original = root/'workdir/LinkTarget/Library/libxmlreaderlo.so.objectlist'
    objects = original.read_text().split()
    for stem in sorted(stems):
        source = src/(stem+'.cxx')
        old = root/'workdir/CxxObject'/(stem+'.o')
        if objects.count(str(old)) != 1:
            raise ValueError('unexpected XML reader object list')
        for path in (source, dest/source.name):
            args = commands[stem].copy()
            target = dest/(old.name+'.control' if path == source else old.name)
            args[args.index('-c')+1] = path
            args[args.index('-o')+1] = target
            if path != source:
                args.extend(['-iquote', source.parent])
            subprocess.run(args, cwd=src, check=True)
            if (old.read_bytes() == target.read_bytes()) != (path == source):
                raise ValueError('review XML reader object '+str(path))
        objects[objects.index(str(old))] = str(dest/old.name)
    (dest/'objects').write_text(' '.join(objects)+'\n')


if __name__ == '__main__':
    build(Path('/src'), Path.cwd(), Path(sys.argv[1]).resolve())
