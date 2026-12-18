from pathlib import Path
import sys,xml.etree.ElementTree as ET
path=Path(sys.argv[1])
s=path.read_text()
assert s.count('</oor:items>')==1 and 'WarnGenericVCL' not in s
extra='<item oor:path="/org.openoffice.Office.UI.Infobar/Enabled"><prop oor:name="WarnGenericVCL" oor:op="fuse"><value>false</value></prop></item>\n'
for key,cmd in [('PROPERTIES','SetDocumentProperties'),('FIND','SearchDialog'),('REPEAT','Repeat'),('UNDO','Undo')]:
    extra+=f'<item oor:path="/org.openoffice.Office.Accelerators/SecondaryKeys/Global"><node oor:name="{key}" oor:op="replace"><prop oor:name="Command" oor:op="fuse"><value xml:lang="en-US">.uno:{cmd}</value></prop></node></item>\n'
s=s.replace('</oor:items>',extra+'</oor:items>')
ET.fromstring(s)
path.write_text(s)
