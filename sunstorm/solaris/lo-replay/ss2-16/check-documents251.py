# SPDX-License-Identifier: MPL-2.0
"""Check the archive and render gates using a saved Calc result and blank inputs."""
import binascii
from pathlib import Path
from PIL import Image
import runpy
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile,ZIP_DEFLATED
import io

driver=runpy.run_path(str(Path(__file__).with_name('exercise-documents251.py')))
package,results=map(Path,sys.argv[1:])
verify,decode=driver['verify'],driver['decode']


def reject(func,*args):
    try:
        func(*args)
    except ValueError:
        return
    raise ValueError('unexpected acceptance')


for app,ext in driver['exts'].items():
    reject(verify,app,(package/('blank.'+ext)).read_bytes())
saved=(results/'calc.ods').read_bytes()
encoded=b'begin 600 saved\r\n'+b''.join(
    binascii.b2a_uu(saved[i:i+45]) for i in range(0,len(saved),45))+b'`\r\nend\r\n'
assert decode(encoded,'saved')==saved
reject(decode,encoded[:-8],'saved')
reject(decode,encoded+encoded,'saved')
reject(decode,encoded,'returned')
assert verify('calc',saved)=='21 and formula 42'
reject(verify,'writer',saved)
with ZipFile(io.BytesIO(saved)) as archive:
    for old,new in [(b'of:=[.A1]*2',b'of:=[.A1]+2'),(b'office:value="42"',b'office:value="41"')]:
        buf=io.BytesIO()
        with ZipFile(buf,'w',compression=ZIP_DEFLATED) as out:
            for file in archive.namelist():
                data=archive.read(file)
                if file=='content.xml':
                    assert old in data
                    data=data.replace(old,new)
                out.writestr(file,data)
        reject(verify,'calc',buf.getvalue())
desk=object.__new__(driver['Documents'])
desk.app='calc'
with TemporaryDirectory() as tmp:
    desk.vm=desk.folder=Path(tmp)
    desk.position=desk.send=lambda *args:None
    frames=[]
    desk.editor=desk.shot=frames.append
    serial=desk.vm/'serial.log'
    prefix=b'document-failed 8\r\n'
    desk.offset=len(prefix)
    serial.write_bytes(prefix+b'document-failed 42\r\n')
    try:
        desk.close_file('saved')
    except RuntimeError as error:
        assert str(error).endswith('exited 42')
        assert frames[-1]=='saved-command-error'
    else:
        raise AssertionError('guest command failure accepted')
    serial.write_bytes(prefix)
    try:
        desk.close_file('returned',timeout=0)
    except TimeoutError:
        assert frames[-1]=='returned-close-timeout'
    else:
        raise AssertionError('missing serial archive accepted')
    serial.write_bytes(prefix+b'begin 600 saved\n'+binascii.b2a_uu(b'ok')+b'`\nend\n')
    assert desk.close_file('saved')==b'ok'
with Image.open(results/'calc-save.png') as frame:
    assert desk.show_content(frame.convert('RGB'))=='21 and formula 42'
print('Archive transport, saved Calc formula, rendering, blank and altered document gates checked')
