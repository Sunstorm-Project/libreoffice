# SPDX-License-Identifier: MPL-2.0
"""Exercise paired formatting changes in the private SS2 guest.
Save and inspect the intermediate ODF before touching the reverse controls.
Keep an adjacent twin unchanged for each reversal and repeat on new rows.
"""
import argparse
from decimal import Decimal
import json
from pathlib import Path
import re
import runpy
import secrets

fmt=runpy.run_path(str(Path(__file__).with_name('exercise-format251.py')))
key=fmt['key']
tools=fmt['tools']


def pairs(app):
    common=[('Bold','ResetAttributes'),('IncrementIndent','DecrementIndent')]
    if app=='writer':
        common.extend([('CenterPara','StartPara'),('ParaspaceIncrease','ParaspaceDecrease')])
    elif app!='calc':
        raise ValueError(app)
    return common


def schedule(app):
    rows=[(None,None)]
    for _ in range(2):
        for setup,reverse in pairs(app):
            rows.extend([(setup,None),(setup,reverse)])
        rows.append((None,None))
    return rows


def length(value):
    number,unit=re.fullmatch(r'(-?\d+(?:\.\d+)?)(cm|mm|in|pt|pc)',value).groups()
    return Decimal(number)*{'cm':3600,'mm':360,'in':9144,'pt':127,'pc':1524}[unit]


def state(props):
    # Compare effective properties rather than unstable automatic style IDs.
    def size(attr):
        return length(props.get(key(attr),'0in'))
    align=props.get(key('fo:text-align'),'start')
    weight=props.get(key('fo:font-weight'),'normal')
    return dict(Bold=weight,CenterPara=align,
                IncrementIndent=size('fo:margin-left'),
                ParaspaceIncrease=(size('fo:margin-top'),size('fo:margin-bottom')))


def verify(app,data,second):
    plan=schedule(app)
    rows=fmt['read_styles'](app,data,row_count=len(plan))
    # Writer may stamp a new revision identifier on a saved paragraph.
    for props in rows:
        props.pop('{http://openoffice.org/2009/office}rsid',None)
        props.pop('{http://openoffice.org/2009/office}paragraph-rsid',None)
    states=[state(r) for r in rows]
    base=state({})
    errors={}
    for i,(setup,reverse) in enumerate(plan):
        value=states[i]
        if not setup:
            if rows[i]!=rows[0] or value!=base:
                raise ValueError(('changed guard',i,rows[i]))
            continue
        if second and reverse:
            if value!=base or any(rows[i].get(key(prop))==expected
                    for prop,expected in fmt['common'].values()):
                errors[i]='did not restore '+str(value)
            continue
        if setup=='Bold':
            ok=value[setup]=='bold'
        elif setup=='CenterPara':
            ok=value[setup]=='center'
        elif setup=='IncrementIndent':
            ok=value[setup]>0
        else:
            ok=min(value[setup])>=0 and max(value[setup])>0
        # Calc can explicitly left-align a number when applying an indent.
        if not ok or any(value[k]!=base[k] for k in base if k!=setup):
            errors[i]='unexpected setup '+str(value)
        if reverse and rows[i]!=rows[i-1]:
            errors[i]='unequal twin styles'
    return rows,errors


class Reverse(fmt['Formatting']):
    def stage(self,second,baseline=None):
        ext=fmt['docs']['exts'][self.app]
        label='saved' if second else 'prepared'
        plan=schedule(self.app)
        attempts={}
        results=None
        files=[]
        try:
            for i,pair in enumerate(plan):
                cmd=pair[int(second)]
                if cmd:
                    self.apply(i,cmd,attempts)
            self.send('sendkey ctrl-home',1)
            self.editor(label+'-styles')
            self.send('sendkey ctrl-s',12)
            data=self.close_file(label)
            rows,errors=verify(self.app,data,second)
            files=[label+'.'+ext,label+'-styles.png']
            if second:
                self.open_file('reopen',self.launch+'returned >/dev/cua/a')
                returned=self.close_file('returned')
                if returned!=data:
                    raise ValueError('formatting changed across reopen')
                for i,(_,reverse) in enumerate(plan):
                    if not reverse and baseline[i]!=rows[i]:
                        raise ValueError(('adjacent row changed',i))
                files.extend(['prepared.'+ext,'returned.'+ext])
            report=label+'-effects.json'
            (self.folder/report).write_text(json.dumps(dict(rows=rows,errors=errors),indent=2))
            files.append(report)
            results=errors
            if errors:
                raise ValueError(errors)
            return rows
        finally:
            for i,(entry,case) in attempts.items():
                expected=plan[i][int(second)]+' row '+str(301+i)
                outcome='blocked' if results is None else 'failed' if i in results else 'effect'
                observed='no verified document' if results is None else results.get(i,expected)
                if not (self.folder/(case+'-after.png')).exists():
                    self.shot(case+'-after')
                captures=[case+s for s in ('-target.png','-pressed.png')
                          if (self.folder/(case+s)).is_file()]
                self.evidence.record(entry,case,expected,observed,case+'-before.png',
                                     case+'-after.png',outcome,artifacts=files+captures)

    def run(self):
        ext=fmt['docs']['exts'][self.app]
        base='/var/tmp/ss'+secrets.token_hex(4)
        target=base+'/sample.'+ext
        self.launch='/bin/ksh /mnt/office-run.sh reopen '+target+' && uuencode '+target+' '
        first='mkdir '+base+' && cp /mnt/blank.'+ext+' '+target+' && chmod 600 '+target+' && '
        command=first+self.launch+'prepared >/dev/cua/a'
        if len(command)>=256:
            raise ValueError('terminal line too long')
        self.open_file('initial',command)
        for i in range(len(schedule(self.app))):
            if i:
                self.send('sendkey ret',.55)
            for digit in str(301+i):
                self.send('sendkey '+digit,.18)
        if self.app=='calc':
            self.send('sendkey ret',1)
        self.editor('numbered')
        baseline=self.stage(False)
        self.open_file('prepared-edit',self.launch+'saved >/dev/cua/a')
        self.stage(True,baseline)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vm',type=Path)
    parser.add_argument('app',choices=['writer','calc'])
    for name in ('output','icons','inventory','receipt'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    desk=Reverse(args.vm,args.app,args.output)
    with desk.monitor:
        desk.evidence=tools['Evidence'](args.output,args.inventory,args.vm,args.app,args.receipt)
        desk.icons=args.icons
        desk.run()
