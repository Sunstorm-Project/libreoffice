from pathlib import Path
import sys,xml.etree.ElementTree as ET

# Calc's animated outline repeatedly invalidates the source cells on
# 8-bit X. Use the normal accessibility setting for new SS2 profiles.
# Keep cursor blinking and animated document graphics independent.
stationary='<item oor:path="/org.openoffice.Office.Common/Accessibility"><prop oor:name="AllowAnimatedOthers" oor:op="fuse"><value>1</value></prop></item>'


def ss2_defaults(s):
    if s.count('</oor:items>')!=1 or 'AllowAnimatedOthers' in s:
        raise ValueError('unexpected SS2 profile template')
    result=s.replace('</oor:items>',stationary+'</oor:items>')
    ET.fromstring(result)
    return result


def create(path):
    s=path.read_text()
    if 'WarnGenericVCL' in s:
        raise ValueError('already configured Motif profile')
    path.write_text(ss2_defaults(s.replace('</oor:items>',extra+'</oor:items>')))

extra='<item oor:path="/org.openoffice.Office.UI.Infobar/Enabled"><prop oor:name="WarnGenericVCL" oor:op="fuse"><value>false</value></prop></item>\n'
for key,cmd in [('PROPERTIES','SetDocumentProperties'),('FIND','SearchDialog'),('REPEAT','Repeat'),('UNDO','Undo')]:
    extra+=f'<item oor:path="/org.openoffice.Office.Accelerators/SecondaryKeys/Global"><node oor:name="{key}" oor:op="replace"><prop oor:name="Command" oor:op="fuse"><value xml:lang="en-US">.uno:{cmd}</value></prop></node></item>\n'

if __name__=='__main__':
    create(Path(sys.argv[1]))
