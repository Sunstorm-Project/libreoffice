from zipfile import ZipFile,ZIP_STORED,ZIP_DEFLATED
from xml.etree import ElementTree as ET
with ZipFile('../stages/blank.odt') as z:
    header=z.read('content.xml').decode().split('<office:body>')[0]
for ext,kind,body in [
 ('ods','spreadsheet','<office:spreadsheet><table:table table:name="Sheet1"><table:table-column/><table:table-row><table:table-cell/></table:table-row></table:table></office:spreadsheet>'),
 ('odg','graphics','<office:drawing><draw:page draw:name="Page 1"/></office:drawing>')]:
    mime='application/vnd.oasis.opendocument.'+kind
    content=header+'<office:body>'+body+'</office:body></office:document-content>'
    manifest='<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.2"><manifest:file-entry manifest:full-path="/" manifest:media-type="'+mime+'"/><manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/></manifest:manifest>'
    for xml in (content,manifest): ET.fromstring(xml)
    with ZipFile('blank.'+ext,'w') as z:
        z.writestr('mimetype',mime,ZIP_STORED)
        z.writestr('content.xml',content,ZIP_DEFLATED)
        z.writestr('META-INF/manifest.xml',manifest,ZIP_DEFLATED)
