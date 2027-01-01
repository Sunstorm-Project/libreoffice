# SPDX-License-Identifier: MPL-2.0
"""Reconcile a single editor's SST251_CONTROL_TRACE with its installed menus.

This reports offered commands and missing or ambiguous bindings. It never
marks a command as exercised. Use only fresh disposable profile traces.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re


def token(text):
    value=2166136261
    units=text.encode('utf-16le')
    for i in range(0,len(units),2):
        value=((value^(units[i]+256*units[i+1]))*16777619)&0xffffffff
    return f'{value:08x}'


def pointer(value):
    if value=='(nil)':
        return 0
    if not re.fullmatch(r'(?:0x)?[0-9A-Fa-f]+',value):
        raise ValueError(('bad handle',value))
    return int(value,16)


def panes(log):
    pending=[]
    for line in log:
        if not line.startswith('control251 '):
            continue
        _,event,*args=line.split()
        if event=='menu':
            root,owner,context,count=map(str,args)
            if context not in ('0','1') or not 0<=int(count)<=65535:
                raise ValueError(line)
            pending.append((pointer(root),pointer(owner),int(context),int(count),[]))
        elif event=='row':
            handle,pos,identifier,child,enabled,checked,digest=args
            _,owner,_,count,rows=pending[-1]
            if (pointer(handle)!=owner or not 0<=int(pos)<count or
                (rows and int(pos)<=rows[-1]['position']) or not 0<int(identifier)<=65535 or
                enabled not in ('0','1') or checked not in ('0','1') or
                not re.fullmatch('[0-9a-f]{8}',digest)):
                raise ValueError(line)
            rows.append(dict(position=int(pos),identifier=int(identifier),child=pointer(child),
                             enabled=enabled=='1',checked=checked=='1',token=digest))
        elif event=='end':
            root,owner,context,_,rows=pending.pop()
            if len(args)!=1 or pointer(args[0])!=owner:
                raise ValueError(line)
            yield root,owner,context,rows
        else:
            raise ValueError(('unknown menu event',event))
    if pending:
        raise ValueError('incomplete menu capture')


def reconcile(catalogue, app, log):
    available=defaultdict(list)
    for item in catalogue:
        if item['app']!=app or item['area'] not in ('menubar','popupmenu'):
            continue
        key=(item['area'],tuple(map(token,item['parents'])),item['kind'],token(item['command']))
        available[key].append(item)
    paths={}
    for sequence,(root,owner,context,rows) in enumerate(panes(log),1):
        area='popupmenu' if context else 'menubar'
        if root==owner:
            paths[root,area]={root:()}
        tree=paths.get((root,area),{})
        parent=tree.get(owner)
        for row in rows:
            child=row.pop('child')
            kind='cascade' if child else 'item'
            key=(area,parent,kind,row['token'])
            matches=available.get(key,[])
            if child and parent is not None:
                path=parent+(row['token'],)
                if child in tree and tree[child]!=path:
                    tree[child]=None
                else:
                    tree[child]=path
            state=('unresolved-parent' if parent is None else 'unlisted' if not matches
                   else 'ambiguous' if len(matches)>1 else 'offered')
            # LO can attach a submenu at runtime to a menuitem such as
            # ObjectMenue. Keep it distinct from a verified exact match.
            if state=='unlisted':
                other='item' if child else 'cascade'
                matches=available.get((area,parent,other,row['token']),[])
                if matches:
                    state='kind-changed' if len(matches)==1 else 'ambiguous'
            yield dict(app=app,area=area,pane=sequence,kind=kind,state=state,path=list(parent) if parent is not None else None,
                       candidates=[m['control'] for m in matches],**row)


def trace_block(data,nonce):
    """Accept only the framed trace from this private launch."""
    if not re.fullmatch('[0-9a-f]{8}',nonce):
        raise ValueError('invalid trace nonce')
    lines=data.splitlines()
    start,=[i for i,line in enumerate(lines) if line==('catalog-start-'+nonce).encode()]
    stop,=[i for i,line in enumerate(lines) if line==('catalog-end-'+nonce).encode()]
    records=lines[start+1:stop]
    if not records or any(not line.startswith(b'control251 ') for line in records):
        raise ValueError('missing or mixed trace')
    trace=b'\n'.join(records)+b'\n'
    # The grammar rejects malformed records and unrelated output.
    if not list(panes(trace.decode('ascii').splitlines())):
        raise ValueError('no menu pane')
    return trace


def survey(catalogue,app,trace,commands):
    """Visibility and sensitivity only. Never grant an action result."""
    items=[item for item in catalogue if item['app']==app and item['area']=='menubar']
    roots={token(c):c for c in commands}
    if len(roots)!=len(commands):
        raise ValueError('duplicate heading tokens')
    seen=defaultdict(set)
    unresolved=[]
    posted=set()
    for row in reconcile(items,app,trace.decode('ascii').splitlines()):
        if row['area']!='menubar':
            continue
        path=row['path']
        if path and len(path)==1 and path[0] in roots:
            posted.add(roots[path[0]])
        if row['state']!='offered':
            unresolved.append(row)
            continue
        key,=row['candidates']
        seen[key].add('enabled' if row['enabled'] else 'disabled')
    rows=[]
    for item in items:
        parents=item['parents']
        if len(parents)>1:
            continue
        key=item['control']
        states=sorted(seen.get(key,())) or ['not-observed']
        rows.append(dict(control=key,states=states))
    return dict(app=app,missing=[c for c in commands if c not in posted],
                direct=rows,unresolved=unresolved)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('app',choices=('writer','calc','draw'))
    parser.add_argument('inventory',type=Path)
    parser.add_argument('log',type=Path)
    args=parser.parse_args()
    count=0
    with args.inventory.open() as source,args.log.open(errors='replace') as log:
        for event in reconcile(map(json.loads,source),args.app,log):
            print(json.dumps(event))
            count+=1
    if not count:
        raise ValueError('no menu rows captured')
