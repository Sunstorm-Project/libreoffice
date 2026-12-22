# SPDX-License-Identifier: MPL-2.0
"""Compile the installed directory list and bundled font rules to Fontconfig SAX calls.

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


def compiled(data, local):
    text = data.decode('ascii')
    if any(ord(c) < 32 and c != '\n' for c in text) or '??' in text:
        raise ValueError('review font XML encoding')
    xml = expat.ParserCreate()
    xml.ordered_attributes = True
    events, pool, offsets, stack, values = [], '', {}, [], []

    def emit(action, *parts):
        nonlocal pool
        value = '\0'.join(parts) + '\0'
        if value not in offsets:
            offsets[value] = len(pool)
            pool += value
        events.append(f'{{ {action}, {xml.CurrentLineNumber}, {offsets[value]} }}')
        if len(pool) > 65535 or xml.CurrentLineNumber > 255:
            raise ValueError('font XML event table overflow')

    def doctype(name, system, public, internal):
        dtd = '/etc/fonts/conf.d/fonts.dtd' if local else 'urn:fontconfig:fonts.dtd'
        if (name, system, public, internal) != ('fontconfig', dtd, None, 0):
            raise ValueError('review font doctype')
        emit('StartDTD251', system)

    def start(name, attrs):
        if not stack:
            valid = name == 'fontconfig' and not attrs
        elif local:
            valid = name in ('match', 'test', 'string', 'edit', 'bool') and len(attrs) <= 6
        else:
            valid = stack == ['fontconfig'] and name in ('dir', 'cachedir') and not attrs
        if not valid or any(not value for value in attrs):
            raise ValueError('review installed font rules')
        stack.append(name)
        emit('Start251', name, *attrs, '')

    def end(name):
        if stack.pop() != name:
            raise ValueError(name)
        emit('End251', name)

    def chars(value):
        if not local:
            if len(stack) == 2:
                values.append((stack[-1], value))
            elif value.strip():
                raise ValueError('unexpected text')
        emit('Text251', value)

    xml.StartDoctypeDeclHandler = doctype
    xml.EndDoctypeDeclHandler = lambda: emit('EndDTD251')
    xml.StartElementHandler, xml.EndElementHandler, xml.CharacterDataHandler = start, end, chars
    xml.Parse(data, True)
    if stack or (not local and values != [('dir', '/usr/openwin/lib/X11/fonts/Type1'),
                                         ('dir', '/usr/openwin/lib/X11/fonts/TrueType'),
                                         ('dir', '/mnt/libreoffice/share/fonts/truetype'),
                                         ('cachedir', '/var/lo37-fc'), ('cachedir', '~/.cache/fontconfig')]):
        raise ValueError('review installed directory order')
    return (json.dumps(text), json.dumps(pool).replace(r'\u0000', r'\000'),
            ',\n        '.join(events + ['{ Stop251, 0, 0 }']))


def xml_source(s, data, local):
    dirs, pool, events = compiled(data, False)
    rules, extra, matches = compiled(local, True)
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
    s = once(s, anchor, '''    enum { Stop251, StartDTD251, EndDTD251, Start251, End251, Text251 };
    static const struct Event251 { unsigned char action, line; unsigned short offset; }
        dirs251[] = { '''+events+''' }, local251[] = { '''+matches+''' };
    static const char directories251[] = '''+dirs+''';
    static const char rules251[] = '''+rules+''';
    const struct Event251 *event251 = NULL;
    const char *pool251 = NULL;
    if (len == sizeof directories251 - 1 && !memcmp (buffer, directories251, len)) {
        pool251 = '''+pool+''';
        event251 = dirs251;
    } else if (len == sizeof rules251 - 1 && !memcmp (buffer, rules251, len)) {
        pool251 = '''+extra+''';
        event251 = local251;
    }
    if (event251) {
        p = NULL;
        if (!FcConfigParseInit (&parse, filename, config, p, load))
            goto bail1;
        if (getenv ("SST251_UI_TRACE"))
            fprintf (stderr, event251 == dirs251 ? "fontdirs251 installed\\n" : "fontdirs251 local\\n");
        for (; event251->action != Stop251; ++event251) {
            const char *part = pool251 + event251->offset;
            parse.line251 = event251->line;
            switch (event251->action) {
                case StartDTD251:
                    FcStartDoctypeDecl (&parse, "fontconfig", part, NULL, 0);
                    break;
                case EndDTD251: FcEndDoctypeDecl (&parse); break;
                case Start251: {
                    const XML_Char *attrs[7];
                    const char *next = part + strlen (part) + 1;
                    int n = 0;
                    while (*next) {
                        attrs[n++] = next;
                        next += strlen (next) + 1;
                    }
                    attrs[n] = NULL;
                    FcStartElement (&parse, part, attrs);
                    break;
                }
                case End251: FcEndElement (&parse, part); break;
                case Text251: FcCharacterData (&parse, part, (int) strlen (part)); break;
            }
            if (parse.error) goto bail3;
        }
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


def font_command(root, name, generated=None):
    raw = subprocess.check_output(['make', '-n', '-W', name+'.c', name+'.lo'], cwd=root, text=True)
    line, = [line for line in raw.splitlines() if line.endswith(' '+name+'.c')]
    args = shlex.split(line)
    compiler = 'sparc-sun-solaris2.7-gcc'
    flags = args[args.index(compiler):args.index('-MT')]
    source = name+'.c'
    if generated is not None:
        if (generated.name, name) == ('trial', 'fccache'):
            flags.append('-DHAVE_MMAP=1')
        flags.extend(['-I'+str(Path(__file__).parent), '-ffile-prefix-map='+str(generated)+'/='])
        source = generated/source
    return [*flags, '-fPIC', '-DPIC', '-c', source]


def build(root, out, config):
    data = config.read_bytes()
    local = (config.parent/'libreoffice/share/fonts/truetype/fc_local.conf').read_bytes()
    (out/'fonts.conf').write_bytes(data)
    (out/'fc_local.conf').write_bytes(local)
    for name, fn in [('fccache', cache_source), ('fcxml', lambda s: defer(xml_source(s, data, local)))]:
        old = (root/(name+'.c')).read_text()
        new = fn(old)
        for variant, text in [('control', old), ('trial', new)]:
            dest = out/variant
            dest.mkdir(exist_ok=True)
            source = dest/(name+'.c')
            source.write_text(text)
            subprocess.run([*font_command(root, name, dest), '-o', dest/(name+'.o')],
                           cwd=root, check=True)


if __name__ == '__main__':
    build(*map(Path, sys.argv[1:]))
