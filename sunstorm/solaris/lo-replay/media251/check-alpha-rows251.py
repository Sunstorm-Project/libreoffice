# SPDX-License-Identifier: MPL-2.0
"""Compare upstream arithmetic, the patched Cairo loop and both SPARC binaries."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

src, changed, old, new = map(Path, sys.argv[1:])
replay = Path(__file__).resolve().parents[1]
api = runpy.run_path(str(replay / 'alpha-rows.py'))
bitmap, cairo = api['units']
original = {p: (src/p).read_text() for p in api['units']}


def reject(source, dest):
    try:
        api['apply'](source, dest)
    except ValueError:
        return
    raise ValueError('accepted unexpected input')


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    inplace = root/'inplace'
    for file, text in original.items():
        (inplace/file).parent.mkdir(parents=True, exist_ok=True)
        (inplace/file).write_text(text)
    api['apply'](src, root)
    api['apply'](inplace, inplace)
    for file in original:
        for tree in (root, inplace):
            if (tree/file).read_bytes() != (changed/file).read_bytes():
                raise ValueError(('different overlay', file))
    reject(inplace, inplace)
    for file, before, after in [
            (bitmap, 'c * a + 127', 'c * a + 128'),
            (cairo, 'get_unpremultiply_table();', 'get_premultiply_table();'),
            (cairo, 'unpremultiply_table[a][true_data[SVP_CAIRO_BLUE]]',
             'unpremultiply_table[a][true_data[SVP_CAIRO_RED]]'),
            (bitmap, '#if '+api['flag'], '#if OTHER'),
            (cairo, '#if '+api['flag'], '#if '+api['flag']+'\n#if OTHER')]:
        for p, text in original.items():
            (inplace/p).write_text(text)
        if before not in original[file]:
            raise ValueError(('missing mutation', before))
        (inplace/file).write_text(original[file].replace(before, after, 1))
        reject(inplace, inplace)

    block, = [match[2] for match in api['block'].finditer(original[bitmap])
              if 'make_premultiply_table_' in match[2]]
    reference = block.split('#else')[0]
    loop = (changed/cairo).read_text()
    start = loop.index('            sal_uInt8 a = true_data[SVP_CAIRO_ALPHA];')
    end = loop.index('            true_data += 4;', start)
    test = r'''
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <initializer_list>
using sal_uInt8 = std::uint8_t;
using sal_uInt16 = std::uint16_t;
namespace ref {
@reference@
}
namespace vcl::bitmap {
#include "alpha-rows.inc"
}
enum { SVP_CAIRO_BLUE, SVP_CAIRO_GREEN, SVP_CAIRO_RED, SVP_CAIRO_ALPHA };
void pixel(sal_uInt8* true_data, const sal_uInt8* xor_data) {
@loop@
}
int main() {
    for (unsigned a = 0; a < 256; ++a)
        for (unsigned c = 0; c < 256; ++c) {
            assert(ref::premultiply(c,a) == vcl::bitmap::premultiply(c,a));
            assert(ref::unpremultiply(c,a) == vcl::bitmap::unpremultiply(c,a));
            std::putchar(ref::premultiply(c,a));
        }
    for (unsigned a = 0; a < 256; ++a)
        for (unsigned c = 0; c < 256; ++c)
            std::putchar(ref::unpremultiply(c,a));
    for (const auto& row : vcl::bitmap::alphaRows251.rows)
        for (auto words : {row.product, row.high, row.low})
            for (unsigned i = 0; i < 16; ++i) {
                std::putchar(words[i] >> 8);
                std::putchar(words[i] & 255);
            }
    using Byte = sal_uInt8;
    for (unsigned a = 0; a < 256; ++a)
        for (unsigned x = 0; x < 256; ++x)
            for (unsigned c = 0; c < 256; ++c) {
                Byte data[] = {Byte(c), Byte(255-c), Byte(c*9+a), Byte(a)};
                const Byte mask[] = {Byte(c*11+x), Byte(c), Byte(c^x), Byte(x)};
                Byte expected[3];
                for (unsigned i = 0; i < 3; ++i)
                    expected[i] = ref::premultiply(ref::unpremultiply(data[i],a)
                                                  ^ ref::unpremultiply(mask[i],x), a);
                pixel(data,mask);
                for (unsigned i = 0; i < 3; ++i)
                    assert(data[i] == expected[i]);
                assert(data[3] == a);
            }
}
'''
    fixture = root/'fixture.cxx'
    fixture.write_text(test.replace('@reference@', reference).replace('@loop@', loop[start:end]))
    subprocess.run(['c++', '-std=c++20', '-O1', '-Wall', '-Wextra', '-Werror',
                    '-fsanitize=address,undefined', '-fno-sanitize-recover=all',
                    '-I', replay, fixture, '-o', root/'check'], check=True)
    tables = subprocess.check_output([root/'check'])
    if len(tables) != 2*65536+24576:
        raise ValueError('incomplete reference')
    for binary, expected in ((old, (1, 1, 0)), (new, (0, 0, 1))):
        data = binary.read_bytes()
        counts = tuple(data.count(t) for t in
                       (tables[:65536], tables[65536:131072], tables[131072:]))
        if counts != expected:
            raise ValueError((binary, counts))
    print('131072 conversions, 16777216 Cairo pixels, both SPARC table layouts verified')
