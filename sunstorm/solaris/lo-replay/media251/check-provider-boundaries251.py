# SPDX-License-Identifier: MPL-2.0
"""Exercise the package gate against forged references and registry ownership."""
import copy
from pathlib import Path
import runpy
import sys

audit = runpy.run_path(str(Path(__file__).with_name('check-provider-split251.py')))
plan = audit['plan']


def test(program):
    images = audit['installed'](program)
    groups = plan['inventory']()
    blob = (program/plan['registry']).read_bytes()
    rows = list(plan['rows'](blob))
    if blob.count(plan['shared_parser']) != 1 or plan['parser_xml'] in blob:
        raise AssertionError('expected one shared URL transformer')
    module = next(iter(groups))
    symbol = next(iter(groups[module].values()))
    index = next(i for i,row in enumerate(rows) if row[2]==symbol)
    def reject(reason, records=rows, files=images):
        try:
            audit['boundaries'](groups,records,files)
        except ValueError as error:
            if reason not in str(error):
                raise
        else:
            raise AssertionError(reason)
    reject('incomplete provider set',files={k:v for k,v in images.items() if k!=module})
    reject('incomplete provider set',rows[:index]+rows[index+1:])
    reject('misdirected constructor',rows+[rows[index]])
    wrong = list(rows)
    wrong[index] = ({'uri':plan['original']},rows[index][1],symbol)
    reject('misdirected constructor',wrong)
    reject('unplanned provider entry',rows+[(rows[index][0],b'',None)])
    for field,extra,reason in [('needed',module,'eager provider'),('defs',symbol,'constructor exports'),
                               ('refs',symbol,'constructor import'),('weak_refs',symbol,'constructor import')]:
        client = copy.copy(images['soffice.bin'])
        setattr(client,field,getattr(client,field)|{extra})
        reject(reason,files={**images,'soffice.bin':client})
    provider = copy.copy(images[module])
    provider.needed = provider.needed | {'liboptional-test.so'}
    reject('extra provider dependency',files={**images,module:provider})
    print('Provider ownership, registry routing and ten rejection cases passed')


if __name__=='__main__':
    test(Path(sys.argv[1]))
