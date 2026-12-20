"""Defer Rasqal for the private, serialized LibreOffice RDF repository."""
from pathlib import Path
import re
import subprocess
import sys

units = ('rdf_init', 'rdf_query', 'rdf_query_results', 'rdf_query_rasqal')


def once(s, old, new):
    if s.count(old) != 1:
        raise ValueError(old)
    return s.replace(old, new)


def loader(names):
    fields = ''.join(f'    __typeof__(&{n}) p_{n};\n' for n in names)
    macros = ''.join(f'#define {n} (*sst_query.p_{n})\n' for n in names)
    bindings = ''.join(f'    api.p_{n} = dlsym(handle, "{n}");\n'
                       f'    if (!api.p_{n}) goto missing;\n' for n in names)
    return '''
#include <dlfcn.h>
struct sst_api {
'''+fields+'''};
extern struct sst_api sst_query __attribute__((visibility("hidden")));
'''+macros, '''
/* The private UNO repository holds its world mutex during query creation.
 * Resolve the entire interface before publishing any callable pointer.
 * Successful handles must survive all result objects and world cleanup. */
struct sst_api sst_query;
static int sst_load_query(void)
{
    static void *loaded;
    struct sst_api api;
    void *handle;
    const char *why;
    if (loaded) return 0;
    handle = dlopen("librasqal-lo.so.3", RTLD_NOW | RTLD_LOCAL);
    if (!handle) goto missing;
'''+bindings+'''
    sst_query = api;
    loaded = handle;
    return 0;
missing:
    why = dlerror();
    fprintf(stderr, "RDF query service unavailable: %s\\n", why ? why : "incomplete Rasqal library");
    if (handle) dlclose(handle);
    return 1;
}
'''


def transform(unit, s):
    if unit == 'rdf_init':
        s = once(s, '  rc = librdf_init_query(world);', '''  /* Preserve configured external worlds and initialization callbacks. */
  if(world->rasqal_world_ptr || world->rasqal_init_handler ||
     (getenv("SST251_PRELOAD_RASQAL") && !strcmp(getenv("SST251_PRELOAD_RASQAL"), "1")))
    rc = librdf_init_query(world);''')
        return once(s, '  return world->rasqal_world_ptr;', '''  if(world->opened && !world->rasqal_world_ptr && librdf_init_query(world))
    return NULL;
  return world->rasqal_world_ptr;''')
    s = once(s, '#include <redland.h>', '#include <redland.h>\n#include "query-api.h"')
    if unit == 'rdf_query_rasqal':
        return s
    if unit == 'rdf_query':
        s = once(s, '  /* Always have rasqal implementation available */', '''  if(world->query_factories && world->rasqal_world_ptr)
    return 0;
  if(sst_load_query()) return 1;''')
        s = once(s, '#include "query-api.h"', '#include "query-api.h"\n#include "query-load.h"')
        # Registration is called by the constructor. Never recurse into it.
        # new_query delegates to get_query_factory; an explicit factory may
        # originate from a different world.
        checks = [None, 'NULL', '1', 'NULL', None, 'NULL']
    else:
        checks = ['0', '-1', 'NULL']
    before, marker, tests = s.partition('\n#ifdef STANDALONE')
    call = '  librdf_world_open(world);'
    chunks = before.split(call)
    if len(chunks) != len(checks)+1:
        raise ValueError('Review query entry points in '+unit)
    out = chunks[0]
    for result, chunk in zip(checks, chunks[1:]):
        out += call
        if result:
            out += '\n  if(librdf_init_query(world)) return '+result+';'
        out += chunk
    return out+marker+tests


def generate(src):
    raw = subprocess.check_output(['sparc-sun-solaris2.7-nm','-u',
        *[src/'.libs'/(n+'.o') for n in units]],text=True)
    names = sorted(set(re.findall(r' U (rasqal_\w+)$',raw,re.M)))
    if len(names) != 50:
        raise ValueError('Review Rasqal calls')
    header, code = loader(names)
    Path('query-api.h').write_text(header)
    Path('query-load.h').write_text(code)
    for unit in units:
        f = unit+'.c'
        Path(f).write_text(transform(unit,(src/f).read_text()))


if __name__ == '__main__':
    generate(Path(sys.argv[1]))
