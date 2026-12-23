# SPDX-License-Identifier: MPL-2.0
"""Compare saved ODF properties in the standard paired SS2 workload."""
from datetime import datetime
from pathlib import Path
import re
import runpy
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

office = '{urn:oasis:names:tc:opendocument:xmlns:office:1.0}'
meta = '{urn:oasis:names:tc:opendocument:xmlns:meta:1.0}'
dc = '{http://purl.org/dc/elements/1.1/}'
stats = {'calc': {'cell-count': 2, 'table-count': 1},
         'writer': {'word-count': 4, 'paragraph-count': 2, 'page-count': 2},
         'draw': {'object-count': 24}}


def require(condition, label):
    if not condition:
        raise ValueError(label)


def properties(app, data):
    root = ET.fromstring(data)
    require(root.tag == office+'document-meta' and len(root) == 1 and
            root[0].tag == office+'meta', (app, 'document root'))
    tags = [dc+'date', meta+'editing-duration', meta+'editing-cycles',
            meta+'document-statistic', meta+'generator']
    require([item.tag for item in root[0]] == tags, (app, 'fixture property list'))
    date, duration, cycles, counts, generator = root[0]
    require(date.text and 'T' in date.text, (app, 'edit timestamp'))
    datetime.fromisoformat(date.text)
    require(re.fullmatch(r'PT(?=\d)(?:\d+H)?(?:\d+M)?(?:\d+(?:\.\d+)?S)?',
                         duration.text or ''), (app, 'editing duration'))
    require(cycles.text == '1' and generator.text, (app, 'cycle count or generator'))
    for key, value in stats[app].items():
        require(counts.get(meta+key) == str(value), (app, key))
    # Only the values of the two clock fields may vary. Keep attributes,
    # child order, full namespace URIs and any nested contents.
    date.text = duration.text = None

    def structure(node):
        return (node.tag, sorted(node.attrib.items()), node.text, node.tail,
                [structure(child) for child in node])

    return structure(root)


def compare(reference, current):
    suite = runpy.run_path(str(Path(__file__).with_name('compare-suite251.py')))
    for app, (folder, ext, _) in suite['apps'].items():
        results = []
        for session in (reference, current):
            path = session/folder/(app+ext)
            suite['saved'](path)
            with ZipFile(path) as archive:
                require(archive.namelist().count('meta.xml') == 1, (path, 'meta.xml'))
                results.append(properties(app, archive.read('meta.xml')))
        require(results[0] == results[1], (app, 'saved properties changed'))
        print(app, 'saved properties match, both clock values validated separately')


if __name__ == '__main__':
    compare(*map(Path, sys.argv[1:]))
