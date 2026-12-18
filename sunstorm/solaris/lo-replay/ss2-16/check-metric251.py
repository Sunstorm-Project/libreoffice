"""Read the first column or row's actual style instead of an arbitrary width."""
import re,sys
from zipfile import ZipFile
from xml.etree import ElementTree as ET
assert 3 <= len(sys.argv) <= 4
ns={k:'urn:oasis:names:tc:opendocument:xmlns:'+k+':1.0' for k in ('style','table')}
def attr(node,k,name):
    return node.attrib['{'+ns[k]+'}'+name]
with ZipFile(sys.argv[1]) as z:
    doc=ET.fromstring(z.read('content.xml'))
    styles=ET.fromstring(z.read('styles.xml'))
for dimension,expected in zip(('column','row'),sys.argv[2:]):
    obj=doc.find('.//table:table//table:table-'+dimension,ns)
    style=attr(obj,'table','style-name')
    props=[st.find('style:table-'+dimension+'-properties',ns)
        for root in (doc,styles) for st in root.findall('.//style:style',ns)
        if st.get('{'+ns['style']+'}name')==style and st.get('{'+ns['style']+'}family')=='table-'+dimension]
    assert len(props)==1,style
    value=attr(props[0],'style',dimension+('-width' if dimension=='column' else '-height'))
    m=re.fullmatch(r'(\d+(?:\.\d+)?)(in|cm|mm|pt)',value)
    inches=float(m[1])/{'in':1,'cm':2.54,'mm':25.4,'pt':72}[m[2]]
    print(dimension,style,value,inches,'inches')
    # One twip of conversion error plus rounding of hundredth mm in ODF.
    assert abs(inches-float(expected))<.001,expected
