"""Build only the private SPARC Cairo scaled-font object in scratch."""
from pathlib import Path
import json
import shlex
import subprocess
import sys


def tune(text, pages=96, idle=32):
    for name, old, value in [('MAX_GLYPH_PAGES_CACHED', 512, pages),
                             ('CAIRO_SCALED_FONT_MAX_HOLDOVERS', 256, idle)]:
        key = f'#define {name} {old}\n'
        if text.count(key) != 1:
            raise ValueError('review Cairo limit ' + name)
        text = text.replace(key, f'#define {name} {value}\n')
    return text


def build(root, dest):
    dest.mkdir()
    entry, = [row for row in json.loads((root/'compile_commands.json').read_text())
              if row['file'] == '../src/cairo-scaled-font.c']
    args = shlex.split(entry['command'])
    if (Path(entry['directory']) != root or args[0] != 'sparc-sun-solaris2.7-gcc'
            or '-mcpu=v7' not in args or args[-2:] != ['-c',entry['file']]
            or args[args.index('-o')+1] != entry['output']):
        raise ValueError('review SPARC compilation')
    original = (root/entry['file']).read_text()
    for name in ('control', 'bounded', 'sizes'):
        obj = dest/(name+'.o')
        cmd = args.copy()
        for opt in ('-o','-MF','-MQ'):
            cmd[cmd.index(opt)+1] = str(obj) + ('.d' if opt == '-MF' else '')
        if name != 'control':
            source = dest/(name+'.c')
            contents = tune(original)
            if name == 'sizes':
                contents += '''
char pageBytes251[sizeof(cairo_scaled_glyph_page_t)];
char fontBytes251[sizeof(cairo_scaled_font_t)];
char glyphBytes251[sizeof(cairo_scaled_glyph_t)];
'''
            source.write_text('#line 1 "../src/cairo-scaled-font.c"\n'+contents)
            cmd[-1] = str(source)
        subprocess.run(cmd, cwd=root, check=True)
        if name == 'control' and obj.read_bytes() != (root/entry['output']).read_bytes():
            raise ValueError('Cairo scaled-font control mismatch')
    subprocess.run(['sparc-sun-solaris2.7-nm','-S',dest/'sizes.o'],check=True)


if __name__ == '__main__':
    build(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
