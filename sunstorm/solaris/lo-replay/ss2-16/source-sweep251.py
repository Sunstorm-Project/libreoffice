# SPDX-License-Identifier: MPL-2.0
"""Inventory tracked sources and rank nearby repeated expressions for manual review.
Run from a Git worktree. Counts are lexical, never estimates of runtime cost.
"""
import collections
import json
from pathlib import Path
import re
import subprocess
import sys

groups = {
    'properties': 'getPropertyValue getPropertyValues getPropertyState getPropertyStates getPropertySetInfo hasPropertyByName GetItemState GetItemIfSet GetItemSet GetAttrSet GetWhich',
    'lookup': 'find lookup getByName hasByName getByIndex getCount getLength GetItem GetObject GetEntry GetModel GetDoc GetDocShell GetViewShell GetShell',
    'conversion': 'OUStringToOString OStringToOUString toUtf8 fromUtf8 createFromAscii getBcp47 getLanguageType getLocale getLanguageTag getScriptType strlen',
    'creation': 'make_unique make_shared createEnumeration createInstance createInstanceWithContext createInstanceWithArguments Clone CreateInstance',
    'layout': 'getWordBoundary getLineBreak getScriptType endOfScript getCharacterIterator GetTextWidth GetTextHeight GetFontMetric GetText GetSize GetBoundRect GetTextNode GetContentNode',
    'services': 'getServiceManager getComponentContext getProcessComponentContext getProcessServiceFactory getConfiguration getDefaultContext supportsService GetSettings GetStyleSettings GetOptions getConfigManager getConfigItem',
    'render': 'GetFont GetColor GetOutputSizePixel GetSizePixel PixelToLogic LogicToPixel GetOutDev GetRenderContext GetWindow Invalidate XtVaGetValues XtGetValues XGetWindowAttributes',
    'filter': 'GetExport GetImport GetNamespaceMap GetToken GetXMLToken GetMM100UnitConverter getFastAttributeValue getOptionalValue getValueByName getValueByIndex getElementType getElementNames getName',
}
names = {n: group for group, items in groups.items() for n in items.split()}
call = re.compile(rb'\b((?:[a-zA-Z_]\w*(?:\(\))?(?:\.|->|::))?(' +
                  b'|'.join(n.encode() for n in names) + rb')(?:<[^<>\n;]{1,64}>)?\s*\([^()\n;]{0,120}\))')
suffix = set('c cpp cxx cc h hh hxx hpp hrc hxx.in inc inl ipp txx m mm java cs py js ts sh pl pm awk bas rdb.in y l ll yy yxx lxx asm s sxx patch diff'.split())


def scan(revision, output):
    root = subprocess.check_output(['git','rev-parse','--show-toplevel'],text=True).strip()
    def git(*args):
        return ['git','-C',root,*args]
    head = subprocess.check_output(git('rev-parse',revision+'^{commit}'),text=True).strip()
    files = subprocess.check_output(git('ls-tree','-rz',head)).split(b'\0')
    counts = collections.Counter()
    hits = collections.Counter()
    pairs = collections.Counter()
    with (output/'sources.tsv').open('w') as index, (output/'pairs.tsv').open('w') as out, \
         subprocess.Popen(git('cat-file','--batch'),stdin=subprocess.PIPE,stdout=subprocess.PIPE) as pipe:
        for row in files:
            if not row:
                continue
            meta, path = row.split(b'\t',1)
            mode, kind, oid = meta.split()
            path = path.decode(errors='surrogateescape')
            ext = path.rsplit('.',1)[-1].lower()
            if kind!=b'blob' or mode==b'120000':
                status='link'
            elif ext not in suffix and not path.startswith('sunstorm/'):
                status='other'
            else:
                pipe.stdin.write(oid+b'\n')
                pipe.stdin.flush()
                actual, kind, size = pipe.stdout.readline().split()
                data = pipe.stdout.read(int(size))
                if actual!=oid or len(data)!=int(size) or pipe.stdout.read(1)!=b'\n':
                    raise ValueError(path)
                status='binary' if b'\0' in data else 'overlay' if path.startswith('sunstorm/') else 'source'
            counts[status]+=1
            print(status,path,sep='\t',file=index)
            if status not in ('overlay','source'):
                continue
            counts[status+'_bytes']+=len(data)
            previous={}
            for match in call.finditer(data):
                expr = match[1]
                family = names[match[2].decode()]
                hits[family]+=1
                pos = match.start()
                last = previous.get(expr)
                previous[expr]=pos
                if last is None or pos-last>2048 or data.count(b'\n',last,pos)>24:
                    continue
                pairs[family]+=1
                print(family,path, data.count(b'\n',0,last)+1,data.count(b'\n',0,pos)+1,
                      ' '.join(expr.decode(errors='replace').split()),sep='\t',file=out)
        pipe.stdin.close()
        if pipe.wait():
            raise RuntimeError('git cat-file failed')
    print(json.dumps(dict(head=head,files=counts,sites=hits,nearby=pairs),indent=2))


if __name__=='__main__':
    scan(sys.argv[1],Path(sys.argv[2]))
