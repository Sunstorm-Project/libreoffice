# SPDX-License-Identifier: MPL-2.0
"""Compile only the installed font directory list to Fontconfig SAX calls.

Leave filename, file I/O, ruleset registration, diagnostics, directory
expansion and cache validation in Fontconfig. Any different input uses
Expat, including files with one additional whitespace character.
"""
import json
from pathlib import Path
import subprocess
import shlex
import sys
from xml.parsers import expat


def once(s, before, after):
    if s.count(before) != 1:
        raise ValueError(before)
    return s.replace(before, after)


def compiled(data):
    text = data.decode('ascii')
    if any(ord(c) < 32 and c != '\n' for c in text) or '??' in text:
        raise ValueError('review fonts.conf encoding')
    xml = expat.ParserCreate()
    events, stack, values = [], [], []
    quote = json.dumps

    def emit(call):
        events.append(f'        parse.line251 = {xml.CurrentLineNumber}; {call};')
        events.append('        if (parse.error) goto bail3;')

    def doctype(name, system, public, internal):
        if (name, system, public, internal) != ('fontconfig', 'urn:fontconfig:fonts.dtd', None, 0):
            raise ValueError('review font doctype')
        emit('FcStartDoctypeDecl (&parse, "fontconfig", "urn:fontconfig:fonts.dtd", NULL, 0)')

    def start(name, attrs):
        if attrs or (not stack and name != 'fontconfig') or (
                stack and (stack != ['fontconfig'] or name not in ('dir', 'cachedir'))):
            raise ValueError('review font rules')
        stack.append(name)
        emit(f'FcStartElement (&parse, {quote(name)}, empty251)')

    def end(name):
        if stack.pop() != name:
            raise ValueError(name)
        emit(f'FcEndElement (&parse, {quote(name)})')

    def chars(value):
        if len(stack) == 2:
            values.append((stack[-1], value))
        elif value.strip():
            raise ValueError('unexpected text')
        emit(f'FcCharacterData (&parse, {quote(value)}, {len(value)})')

    xml.StartDoctypeDeclHandler = doctype
    xml.EndDoctypeDeclHandler = lambda: emit('FcEndDoctypeDecl (&parse)')
    xml.StartElementHandler, xml.EndElementHandler, xml.CharacterDataHandler = start, end, chars
    xml.Parse(data, True)
    if stack or values != [('dir', '/usr/openwin/lib/X11/fonts/Type1'),
                           ('dir', '/usr/openwin/lib/X11/fonts/TrueType'),
                           ('dir', '/mnt/libreoffice/share/fonts/truetype'),
                           ('cachedir', '/var/lo37-fc'), ('cachedir', '~/.cache/fontconfig')]:
        raise ValueError('review installed directory order')
    return quote(text), '\n'.join(events)


def xml_source(s, data):
    exact, events = compiled(data)
    # Error messages need a line number even when Expat is not running.
    if s.count('parse->parser') != 3 or s.count('XML_GetCurrentLineNumber (parse->parser)') != 2:
        raise ValueError('review parser users')
    s = s.replace('XML_GetCurrentLineNumber (parse->parser)',
                  '(parse->parser ? XML_GetCurrentLineNumber (parse->parser) : parse->line251)')
    s = once(s, '    parse->parser = parser;', '    parse->parser = parser;\n    parse->line251 = 1;')
    import re
    field, = re.findall(r'^    XML_Parser\s+parser;', s, re.M)
    s = once(s, field, field+'\n    int line251;')
    anchor = '    p = XML_ParserCreate ("UTF-8");'
    s = once(s, anchor, '''    static const char installed251[] = '''+exact+''';
    if (len == sizeof installed251 - 1 && !memcmp (buffer, installed251, len)) {
        const XML_Char *empty251[] = { NULL };
        p = NULL;
        if (!FcConfigParseInit (&parse, filename, config, p, load))
            goto bail1;
        if (getenv ("SST251_UI_TRACE"))
            fprintf (stderr, "fontdirs251 installed\\n");
'''+events+'''
        goto parsed251;
    }
    if (getenv ("SST251_UI_TRACE"))
        fprintf (stderr, "fontdirs251 xml\\n");
'''+anchor)
    s = once(s, '    error = parse.error;', 'parsed251:\n    error = parse.error;')
    return once(s, '    XML_ParserFree (p);', '    if (p) XML_ParserFree (p);')


def defer(s):
    s = once(s, '#include "fcint.h"', '''#include "fcint.h"
#include <dlfcn.h>
#include "font-rules251.h"''')
    s = once(s, '    int line251;', '''    int line251;
    const SstFontRules251 *rules251;''')
    s = once(s, '    parse->line251 = 1;', '''    parse->line251 = 1;
    parse->rules251 = NULL;''')
    s = s.replace('XML_GetCurrentLineNumber (parse->parser)', 'parse->rules251->GetCurrentLineNumber64 (parse->parser)')
    s = once(s, '    XML_Parser    p;', '''    void *handle251 = NULL;
    const SstFontRules251 *api251 = NULL;
    XML_Parser    p;''')
    s = once(s, '    p = XML_ParserCreate ("UTF-8");', '''    handle251 = dlopen ("libsstfontrules.so", RTLD_NOW | RTLD_LOCAL);
    if (handle251) {
        SstRulesEntry251 entry251 = (SstRulesEntry251)dlsym (handle251, "sst_font_rules_v1");
        if (entry251)
            api251 = entry251 ();
    }
    if (!api251) {
        const char *reason251 = dlerror ();
        FcConfigMessage (NULL, FcSevereError, "font rules provider: %s",
                         reason251 ? reason251 : "missing parser interface");
        if (handle251) dlclose (handle251);
        return FcFalse;
    }
    p = api251->ParserCreate ("UTF-8");''')
    s = once(s, '    XML_SetUserData (p, &parse);', '''    parse.rules251 = api251;
    api251->SetUserData (p, &parse);''')
    for fn in ('SetDoctypeDeclHandler','SetElementHandler','SetCharacterDataHandler',
               'GetBuffer','ParseBuffer','ErrorString','GetErrorCode','ParserFree'):
        s = once(s, 'XML_'+fn+' (', 'api251->'+fn+' (')
    return once(s, 'bail1:\n    if (error && complain) {', '''bail1:
    if (handle251 && dlclose (handle251)) {
        FcConfigMessage (NULL, FcSevereError, "cannot release font rules provider");
        return FcFalse;
    }
    if (error && complain) {''')


def cache_source(s):
    # Keep Fontconfig's small-file and filesystem policy. A mapping error
    # on a selected cache may not silently create a private heap copy.
    if s.count('munmap (cache,') != 2 or s.count('mmap (0, fd_stat->st_size, PROT_READ, MAP_SHARED, fd, 0)') != 1:
        raise ValueError('review cache ownership')
    s = once(s, '''#  if defined(HAVE_POSIX_FADVISE) && defined(POSIX_FADV_WILLNEED)
\tposix_fadvise (fd, 0, fd_stat->st_size, POSIX_FADV_WILLNEED);
#  endif''', '    /* Map on demand. Do not read ahead the whole cache. */')
    s = once(s, '\tif (cache == MAP_FAILED)\n\t    cache = NULL;', '''    if (cache == MAP_FAILED) {
            perror ("Fontconfig cache mmap");
            return NULL;
        }''')
    return once(s, '    /* Mark allocated caches so they\'re freed rather than unmapped */',
                '''    if (getenv ("SST251_UI_TRACE"))
        fprintf (stderr, "fontmap251 %s %lu\\n", allocated ? "read" : "mapped",
                 (unsigned long) fd_stat->st_size);
    /* Mark allocated caches so they're freed rather than unmapped */''')


def build(root, out, config):
    data = config.read_bytes()
    (out/'fonts.conf').write_bytes(data)
    for name, fn in [('fccache', cache_source), ('fcxml', lambda s: defer(xml_source(s, data)))]:
        old = (root/(name+'.c')).read_text()
        new = fn(old)
        raw = subprocess.check_output(['make', '-n', '-W', name+'.c', name+'.lo'], cwd=root, text=True)
        line, = [line for line in raw.splitlines() if line.endswith(' '+name+'.c')]
        args = shlex.split(line)
        compiler = 'sparc-sun-solaris2.7-gcc'
        prefix = args[args.index(compiler):args.index('-MT')]
        for variant, text in [('control', old), ('trial', new)]:
            dest = out/variant
            dest.mkdir(exist_ok=True)
            source = dest/(name+'.c')
            source.write_text(text)
            flags = ['-DHAVE_MMAP=1'] if (variant,name) == ('trial','fccache') else []
            subprocess.run([*prefix, *flags, '-I'+str(Path(__file__).parent), '-fPIC', '-DPIC', '-c', '-o', str(dest/(name+'.o')),
                            '-ffile-prefix-map='+str(dest)+'/=', str(source)], cwd=root, check=True)


if __name__ == '__main__':
    build(*map(Path, sys.argv[1:]))
