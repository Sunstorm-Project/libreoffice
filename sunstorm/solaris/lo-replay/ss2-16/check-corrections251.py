# SPDX-License-Identifier: MPL-2.0
"""Validate the separate Writer AutoCorrect guest exercise."""
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile


def check(path, log):
    # The marker counts all source rows, including one empty entry.
    if b'stockCorrections251 2473' not in log.read_bytes().splitlines():
        raise ValueError('missing shared en-US document list match')
    with ZipFile(path) as doc:
        if doc.testzip() or doc.read('mimetype') != b'application/vnd.oasis.opendocument.text':
            raise ValueError('invalid text document')
        root = ET.fromstring(doc.read('content.xml'))
    ns = {k:'urn:oasis:names:tc:opendocument:xmlns:'+k+':1.0' for k in ('text','office')}
    paras = root.findall('./office:body/office:text//text:p', ns)
    for p in paras:
        if any(p.find('.//text:'+tag,ns) is not None for tag in ('s','tab','line-break')):
            raise ValueError('unexpected whitespace control')
    text = [''.join(p.itertext()) for p in paras]
    if text != ['Sunstorm SS2','Second page the x the x']:
        raise ValueError(('expected both stock corrections',text))
    print('Shared en-US list and both saved Writer substitutions verified')


if __name__ == '__main__':
    check(*map(Path,sys.argv[1:]))
