"""Rebuild the five ICU i18n callers, keeping ICU common in the desktop."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import shlex
import subprocess
import sys

units = ('tools/source/stream/stream', 'svl/source/misc/PasswordHelper',
         'sfx2/source/doc/objmisc', 'i18nutil/source/utility/unicode',
         'sc/source/core/tool/interpr1')


def once(s, old, new):
    if s.count(old) != 1:
        raise ValueError(old)
    return s.replace(old, new)


def transform(unit, s, out):
    if unit == 'stream':
        s = once(s, 'UErrorCode uerr = U_ZERO_ERROR;',
                 'const auto& detector = sstlang251::get();\n    UErrorCode uerr = U_ZERO_ERROR;')
        for name in ('open', 'close', 'detectAll', 'setText', 'getName', 'getConfidence'):
            s = s.replace('ucsdet_'+name+'(', 'detector.'+name+'(')
        s = once(s, '[ucd] { detector.close', '[ucd, &detector] { detector.close')
    elif unit == 'PasswordHelper':
        s = once(s, '''icu::RegexMatcher aRegexMatcher(sRegex, sPassword, 0, aStatus);

        if (aRegexMatcher.matches(aStatus))''',
                 '''if (sstlang251::get().matches(sRegex, sPassword, 0, aStatus, false))''')
    elif unit == 'objmisc':
        s = once(s, '''icu::RegexMatcher rmatch1(usRegex, usInput, rMatcherFlags, status);
        if (rScriptURL.startsWith(allowedEvent) || rmatch1.matches(status))''',
                 '''if (sstlang251::get().matches(usRegex, usInput, rMatcherFlags, status,
                                      rScriptURL.startsWith(allowedEvent)))''')
    elif unit == 'unicode':
        s = once(s, '#include <unicode/numfmt.h>',
                 '#include "percent251.hxx"\n#include <unicode/numfmt.h>')
        s = once(s, '    // get a currency formatter for this locale ID', '''
    int sep = sstlang251::percentSeparator(dNumber, rLangTag.getBcp47());
    if (sep >= 0) {
        auto n = static_cast<sal_Int32>(dNumber);
        return OUString::number(n) + (sep == 0 ? u"%"_ustr :
                sep == 0x00a0 ? u"\\u00a0%"_ustr : u"\\u202f%"_ustr);
    }''')
        s = once(s, '''std::unique_ptr<icu::NumberFormat> xF(
        icu::NumberFormat::createPercentInstance(aLocale, errorCode));
    if(U_FAILURE(errorCode))''', '''icu::UnicodeString output;
    if (!sstlang251::get().percent(aLocale, dNumber, errorCode, output))''')
        s = once(s, '''    icu::UnicodeString output;
    xF->format(dNumber/100, output);
''', '')
    elif unit == 'interpr1':
        start = s.index('    const icu::UnicodeString aIcuExpression(')
        end = s.index('\n}', start)
        body = s[start:end]
        body = re.sub(r'PushIllegalArgument\(\);\s+return;', 'return Result::Invalid;', body)
        body = once(body, 'PushError( FormulaError::NotAvailable);\n            return;',
                    'return Result::Unavailable;')
        body = body.replace('PushString( aResult);', 'result = aResult;')
        body = once(body, '        return;', '        return Result::Text;')
        if 'Push' in body or body.count('result = aResult;') != 2 or 'setTimeLimit(' not in body:
            raise ValueError('Check Calc regex control flow')
        (out/'formula251.inc').write_text(body+'\n    return Result::Text;\n')
        s = s[:start]+'''    OUString result;
    switch (sstlang251::get().formula(aExpression, aText, aReplacement, nOccurrence,
                                      bReplacement, bGlobalReplacement, result)) {
        case sstlang251::Result::Text: PushString(result); break;
        case sstlang251::Result::Invalid: PushIllegalArgument(); break;
        case sstlang251::Result::Unavailable: PushError(FormulaError::NotAvailable); break;
    }'''+s[end:]
    else:
        raise ValueError(unit)
    i = s.index('#include <unicode/')
    return s[:i]+'#include "language-ops251.hxx"\n'+s[i:]


def compile_unit(job):
    unit, args = job
    with open(unit+'.log', 'w') as log:
        subprocess.run(args, cwd='/src', stdout=log, stderr=log, check=True)


def prepare(base, calc):
    out = Path.cwd()
    commands = Path('commands').read_text().splitlines()
    jobs = []
    for unit in units:
        name = Path(unit).name
        src = unit+'.cxx'
        dest = out/(name+'.cxx')
        dest.write_text(transform(name, (Path('/src')/src).read_text(), out))
        line, = [l for l in commands if ' -c $S/'+src+' ' in l]
        cmd = line[line.index('sparc-sun-solaris2.7-g++ '):]
        for key, value in (('$S/', '/src/'), ('$W/', '/tmp/check/workdir/'),
                           ('$B/', '/tmp/check/'), ('$I/', '/tmp/check/instdir/')):
            cmd = cmd.replace(key, value)
        args = shlex.split(cmd)
        old = '/tmp/check/workdir/CxxObject/'+unit+'.o'
        if args[args.index('-o')+1] != old or '-fPIC' not in args or set(args) & {'&&','-MF','-MD','-MMD'}:
            raise ValueError(unit)
        args[args.index(old)] = str(dest.with_suffix('.o'))
        args[args.index('/src/'+src)] = str(dest)
        args += ['-Os', '-I'+str(Path('/src',unit).parent)]
        if name in ('stream','objmisc','unicode'):
            args += ['-ffunction-sections']
        jobs.append((name, args))
        if name == 'unicode':
            provider = args.copy()
            provider[provider.index(str(dest))] = str(out/'language-ops251.cxx')
            provider[provider.index(str(dest.with_suffix('.o')))] = str(out/'provider.o')
            jobs.append(('provider', provider))
    for directory, response, order, group in (
            (base, 'inputs', 'order.ld', units[:-1]),
            (calc, 'libsclo.so.list', 'libsclo.so.order', units[-1:])):
        items = (directory/response).read_text().split()
        layout = (directory/order).read_text()
        for unit in group:
            old, = [p for p in items if p.endswith('/'+unit+'.o')]
            new = str(out/(Path(unit).name+'.o'))
            items[items.index(old)] = new
            layout = layout.replace(old+'(', new+'(')
        if directory == base:
            dep, = [p for p in items if p.endswith('/libicui18n.so.78')]
            items.remove(dep)
        (out/response).write_text('\n'.join(items)+'\n')
        (out/order).write_text(layout)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(compile_unit, jobs))


if __name__ == '__main__':
    prepare(*map(Path, sys.argv[1:]))
