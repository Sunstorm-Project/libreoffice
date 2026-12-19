"""Match extension listeners and profile backup defaults to the configured Solaris feature set."""
from pathlib import Path
import re
import sys


def configure(header, rc):
    enabled, = re.findall(r'^#define\s+HAVE_FEATURE_EXTENSIONS[ \t]+([01])[ \t]*$',
                          header.read_text(), re.MULTILINE)
    if enabled == '1':
        return
    if rc.is_symlink() or not rc.is_file():
        raise ValueError('expected a staged sofficerc file')
    original = rc.read_bytes()
    key = b'SecureUserConfigExtensions='
    entries = [line for line in original.splitlines() if line.startswith(key)]
    if entries == [key+b'false']:
        return
    if entries != [key+b'true']:
        raise ValueError('unexpected extension backup setting')
    # BackupFileHelper::tryPush still saves the normal profile. Only
    # tryPushExtensionInfo would require the disabled extension subsystem.
    updated, count = re.subn(rb'^SecureUserConfigExtensions=true(?=\r?$)',
                             key+b'false', original, flags=re.MULTILINE)
    if count != 1:
        raise ValueError('extension backup substitution failed')
    rc.write_bytes(updated)


def listeners(path, start, stop):
    source = path.read_text()
    marker = '#include <com/sun/star/deployment/ExtensionManager.hpp>'
    if source.count(marker) != 1 or source.count(start) != 1 or source.count(stop) != 1:
        raise ValueError('unexpected extension listener in '+str(path))
    begin = source.index(start)
    end = source.index(stop, begin)
    block = source[begin:end]
    if block.count('ExtensionManager::get(') != 1 or block.count('addModifyListener(') != 1:
        raise ValueError('unexpected listener body in '+str(path))
    guard = '#if HAVE_FEATURE_EXTENSIONS\n'
    if source[:begin].endswith(guard):
        if not block.endswith('#endif\n') or '#include <config_extensions.h>' not in source:
            raise ValueError('incomplete extension guard in '+str(path))
        return
    guarded = source[:begin] + guard + block + '#endif\n' + source[end:]
    path.write_text(guarded.replace(marker, '#include <config_extensions.h>\n'+marker))


def adapt(language, tags):
    listeners(language, '    // request to be notified if an extension has been added/removed',
              '}\n\n// css::util::XModifyListener')
    listeners(tags, '    // register as listener at package manager',
              '    // register as listener at configuration')


if __name__ == '__main__':
    action, first, second = sys.argv[1:]
    {'listeners': adapt, 'backup': configure}[action](Path(first), Path(second))
