from pathlib import Path
from hashlib import sha256

# Apply only to the reviewed libsolcompat used by the private 2.5.1 SDK.
# Reassess when the upstream implementation or its registration ABI changes.
def prepare_exit_handlers(root):
    source = root / 'src/cxa_atexit.c'
    if sha256(source.read_bytes()).hexdigest() != 'cd74643fce116c5d17894592c8ce346dcc53298fe893c737c7e5ec91c164a169':
        raise ValueError('review libsolcompat exit handler source')
    source.write_bytes(Path(__file__).with_name('cxa-atexit251.c').read_bytes())


prepare_exit_handlers(Path.cwd())

for file,names in [('strtofloat',['wcstod_l']),('wchar',['wcstol_l','wcstoul_l'])]:
 p=Path('src/'+file+'.c')
 s=p.read_text()
 for name in names:
  assert name in s
  s=s.replace(name,'sst251_'+name)
 if file=='strtofloat':
  i=s.index('        _LC_charmap_t *map')
  j=s.index('    }',i)
  s=s[:i]+'        input.wide_radix = 0; /* Only ASCII C locale radix supported. */\n'+s[j:]
 p.write_text(s)
p=Path('src/hwcap.c')
s=p.read_text()
a=s.index('    /* Use non-cancellation-point syscalls')
b=s.index('    for (size_t i = 0; i < used',a)
p.write_text(s[:a]+'''    extern size_t sst251_aux(void *,size_t);
    used=sst251_aux(startup,sizeof startup);
'''+s[b:])
p=Path("src/memory.c")
s=p.read_text()
i=s.index('static mmap64_fn_t orig_mmap64')
j=s.index('/* Now include',i)
s=s[:i]+'''#include <errno.h>
static void *orig_mmap64(void *addr,size_t n,int prot,int flags,int fd,long long off) {
    if (off<0 || off>2147483647LL || n>2147483648ULL-(unsigned long long)off) {
        errno=EOVERFLOW;
        return (void*)-1;
    }
    if (!orig_mmap) {errno=ENOSYS;return (void*)-1;}
    return orig_mmap(addr,n,prot,flags,fd,(long)off);
}
static void init_real_mmap(void) {
    if (!orig_mmap) orig_mmap=(mmap_fn_t)dlsym(RTLD_NEXT,"mmap");
}
''' +s[j:]
p.write_text(s)
