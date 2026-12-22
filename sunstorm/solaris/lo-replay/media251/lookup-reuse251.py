"""Private placement by caller references and shared-core probes."""
from collections import OrderedDict
from pathlib import Path
import runpy
import struct
import sys

ops = runpy.run_path(str(Path(__file__).with_name('reloc-order251.py')))
lib, check, core, apps = (ops[k] for k in ('ops','check','core','apps'))
caps = (16,32,64,128,256)


def requests(image, section):
    return list(dict.fromkeys(info>>8 for _,info,_ in
                struct.iter_unpack('>III',image.bytes(section)) if info>>8))


def arrange(images):
    shared = images[core]
    first_seen = dict.fromkeys(range(shared.ds[7]))
    chains = dict(shared.chains())
    nb = shared.word(shared.sec['.hash'][4])
    for section in ('.rela.dyn','.rela.plt'):
        for name in (core,*apps):
            image = images[name]
            for i in requests(image,section):
                if name == core:
                    first_seen[i] = None
                text = image.names[i]
                for j in chains.get(lib['bucket'](text,nb),()):
                    first_seen[j] = None
                    if shared.names[j]==text and shared.sy[j][-1]:
                        break
    first_seen.update((i,None) for i in range(len(shared.sy)))
    return lib['place'](shared,list(first_seen))


def symbol_pages(name, image, i, size=4096):
    yield name,(image.ds[4]+16*i)//size
    start = image.ss[4]+image.sy[i][0]
    for page in range(start//size,(start+len(image.names[i]))//size+1):
        yield name,page


def pages(images, app, sections, scope, visit=symbol_pages):
    tables = {}
    for n in scope:
        image = images[n]
        off = image.sec['.hash'][4]
        tables[n] = off,image.word(off),dict(image.chains())
    for section in sections:
        for name in (core,app):
            image = images[name]
            for i in requests(image, section):
                yield from visit(name,image,i)
                text = image.names[i]
                for n in scope:
                    provider = images[n]
                    off,nb,chains = tables[n]
                    k = lib['bucket'](text,nb)
                    yield n,(off+8+4*k)//4096
                    for j in chains.get(k,()):
                        yield from visit(n,provider,j)
                        if provider.names[j]==text and provider.sy[j][-1]:
                            break
                        yield n,(off+8+4*(nb+j))//4096
                    else:
                        continue
                    break


def misses(stream, cap):
    cache = OrderedDict()
    total = 0
    for key in stream:
        if key in cache:
            cache.move_to_end(key)
        else:
            total += 1
            cache[key] = True
            if len(cache)>cap:
                cache.popitem(last=False)
    return total


def compare(before,after):
    for app in apps:
        for sections in [('.rela.dyn',),('.rela.dyn','.rela.plt')]:
            for scope in ((core,), (core,app), (app,core)):
                rows = []
                for images in (before,after):
                    stream = list(pages(images,app,sections,scope))
                    rows.append([misses(stream,c) for c in caps])
                print(app,len(sections),scope,*rows,flush=True)
                check(all(x>=y for x,y in zip(*rows)), 'combined lookup model regression')


def generate(src, out):
    images = {n:ops['read_image'](src,n) for n in (core,*apps)}
    candidate = arrange(images)
    after = {core:candidate}
    for app in apps:
        image = images[app]
        first = image.ds[7]
        order = list(dict.fromkeys([*range(first),*requests(image,'.rela.dyn'),
                                   *requests(image,'.rela.plt'),*range(first,len(image.sy))]))
        after[app] = lib['place'](image,order)
    index = runpy.run_path(str(Path(__file__).with_name('definition-index251.py')))
    def filtered(group):
        return {n:index['generate'](image)[0] for n,image in group.items()}
    compare(filtered(images),filtered(after))
    out.mkdir()
    (out/'requires-definition-index').write_text('Use --definition-index when staging this layout.\n')
    for n in (core,*apps):
        target = out/n
        target.write_bytes(after[n].b)
        target.chmod(0o755)


if __name__=='__main__':
    generate(*map(Path,sys.argv[1:]))
