"""Install a tiny en-US word list only in an isolated Solaris test profile."""
from pathlib import Path
import sys, xml.etree.ElementTree as ET
root=Path(sys.argv[1])
p=root/'lean-profile.xcu'
text=p.read_text()
assert text.count('</oor:items>')==1 and 'SunstormTest251' not in text
items='''<item oor:path="/org.openoffice.Office.Linguistic/ServiceManager/Dictionaries">
<node oor:name="SunstormTest251" oor:op="replace">
<prop oor:name="Locations"><value>file:///mnt/test251.dic file:///mnt/test251.aff</value></prop>
<prop oor:name="Format"><value>DICT_SPELL</value></prop>
<prop oor:name="Locales"><value>en-US</value></prop>
</node></item>
'''
text=text.replace('</oor:items>',items+'</oor:items>')
ET.fromstring(text)
(root/'test251.aff').write_text('SET UTF-8\nTRY abcdefghijklmnopqrstuvwxyz\n')
(root/'test251.dic').write_text('4\nSunstorm\nsecond\npage\nsolar\n')
p.write_text(text)
