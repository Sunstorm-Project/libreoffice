# SPDX-License-Identifier: MPL-2.0
"""Use the upstream scalar call sites and small exact integer tables on SPARC."""
from pathlib import Path
import re
import sys

bitmap = Path('vcl/source/bitmap/BitmapTools.cxx')
cairo = Path('vcl/headless/CairoCommon.cxx')
units = (bitmap, cairo)
flag = 'ENABLE_WASM_STRIP_PREMULTIPLY'
block = re.compile(r'^#if (!?)'+flag+r'\n(.*?)^#endif\n', re.M | re.S)


def replace(match):
    body = match[2]
    if re.search(r'^#(?!else)',body,re.M):
        raise ValueError('review nested alpha directives')
    if match[1]:
        if not body or not all(re.fullmatch(
                r' +vcl::bitmap::lookup_table const *& ((?:un)?premultiply)_table = '
                r'vcl::bitmap::get_\1_table\(\);', line)
                   for line in body.splitlines()):
            raise ValueError('review alpha table consumers')
        return ''
    scalar, table = body.split('#else\n')
    if 'make_premultiply_table_' in table:
        if any(text not in scalar or text not in table for text in
               ('(a == 0) ? 0 : (c * 255 + a / 2) / a;', '(c * a + 127) / 255;')):
            raise ValueError('review alpha rounding')
        return Path(__file__).with_name('alpha-rows.inc').read_text()
    # Check that each channel and its opacity correspond in both branches.
    reduced = re.sub(r'vcl::bitmap::((?:un)?premultiply)\(([^,]+), (\w+)\)',
                     r'\1_table[\3][\2]',scalar)
    if reduced != table:
        raise ValueError('review scalar conversions')
    if 'xor_data' not in scalar:
        return scalar
    channels = ('SVP_CAIRO_BLUE','SVP_CAIRO_GREEN','SVP_CAIRO_RED')
    for c in channels:
        if (scalar.count('true_data['+c+']') != 2 or scalar.count('xor_data['+c+']') != 1
                or 'true_data['+c+'], a)' not in scalar or 'xor_data['+c+'], xor_a)' not in scalar):
            raise ValueError('review Cairo XOR channel ordering')
    # An opaque destination and source need only the original byte XOR.
    # A transparent source contributes zero to an opaque destination.
    fast = '            if (a == 255 && (xor_a == 255 || xor_a == 0))\n            {\n'
    fast += '                if (xor_a == 255)\n                {\n'
    for c in channels:
        fast += f'                    true_data[{c}] ^= xor_data[{c}];\n'
    fast += '                }\n            }\n            else\n            {\n'
    return fast + ''.join('    '+s for s in scalar.splitlines(True)) + '            }\n'


def apply(src, out):
    for file, expected in ((bitmap,3),(cairo,4)):
        source = (src/file).read_text()
        result, count = block.subn(replace, source)
        if count != expected or flag in result or 'premultiply_table' in result:
            raise ValueError(('review alpha table sites',file,count))
        (out/file).parent.mkdir(parents=True,exist_ok=True)
        with (out/file).open('w' if src == out else 'x') as target:
            target.write(result)


if __name__ == '__main__':
    root = Path(sys.argv[1])
    apply(root, root)
