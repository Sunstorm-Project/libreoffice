from pathlib import Path
import os
os.environ.update(SST251_LOCAL_CALLS='1',STRICT='1')
import desktop251 as d
unit='sw/source/uibase/dialog/SwSpellDialogChildWindow'
s=Path('/src/'+unit+'.cxx').read_text()
start=s.index('            std::unique_ptr<weld::MessageDialog> xBox(',s.index('STR_DICTIONARY_UNAVAILABLE'))
end=s.index('            LockFocusNotification( false );',start)
block=s[start:end]
assert 'VclMessageType::Info,' in block and 'VclButtonsType::Ok,' in block
assert block.strip().endswith('xBox->run();') and block.count('xBox->')==1
s=s[:start]+'''            if (!info251(xSpellController->getDialog(), sInfo))
            {
'''+block+'            }\n'+s[end:]
(d.m/'info251.cxx').write_text('#include "info251.hxx"\n'+s)
objects=d.liblists['libswlo.so'].read_text()
old='/tmp/check/workdir/CxxObject/'+unit+'.o'
assert objects.count(old)==1
(d.m/'info251.list').write_text(objects.replace(old,str(d.m/'info251.o')))
