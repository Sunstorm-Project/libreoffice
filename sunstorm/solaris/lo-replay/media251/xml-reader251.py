# SPDX-License-Identifier: MPL-2.0
"""Build the paired XML reader objects using the configured Solaris recipes."""
from pathlib import Path
import runpy
import subprocess
import sys

here = Path(__file__).resolve().parent
units = ('span', 'xmlreader')


def header(src, root):
    # Inline, read-only and private to this build. No new exported symbols,
    # object state or constructor calls. Do not retain the borrowed bytes.
    name = Path('xmlreader/xmlreader.hxx')
    h = (src/'include'/name).read_text()
    marker = '    const OUString& getUrl() const { return fileUrl_;}'
    if h.count(marker)!=1 or h.count('#include <stack>')!=1:
        raise ValueError('review XML reader header')
    reader = (src/'xmlreader/source/xmlreader.cxx').read_text()
    if 'pos_ = static_cast< char * >(fileAddress_);' not in reader or 'end_ = pos_ + fileSize_;' not in reader:
        raise ValueError('review initial XML mapping')
    path = root/name
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x') as stream:
        stream.write(h.replace('#include <stack>','#include <stack>\n#include <string_view>').replace(
            marker,marker+"""
    SAL_DLLPRIVATE std::string_view initialXml251() const {
        if (pos_ != fileAddress_ || fileSize_ > SAL_MAX_INT32) return {};
        return {pos_, static_cast<std::size_t>(fileSize_)};
    }"""))


def generate(src, dest):
    dest.mkdir()
    header(src,dest)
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
                args.insert(1, '-I'+str(dest))
                args.extend(['-iquote', source.parent])
            subprocess.run(args, cwd=src, check=True)
            if (old.read_bytes() == target.read_bytes()) != (path == source):
                raise ValueError('review XML reader object '+str(path))
        objects[objects.index(str(old))] = str(dest/old.name)
    (dest/'objects').write_text(' '.join(objects)+'\n')


if __name__ == '__main__':
    build(Path('/src'), Path.cwd(), Path(sys.argv[1]).resolve())
