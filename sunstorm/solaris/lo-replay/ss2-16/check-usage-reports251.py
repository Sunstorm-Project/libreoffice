# SPDX-License-Identifier: MPL-2.0
"""Independent examples for the indexed discovery and UFS request reports."""
import binascii
from collections import Counter
from pathlib import Path
import runpy
import unittest

here = Path(__file__).resolve().parent
use = runpy.run_path(str(here/'discovery-use251.py'))
width = runpy.run_path(str(here/'request-width251.py'))


class LaunchContext(unittest.TestCase):
    def test_registration_rows(self):
        verify = runpy.run_path(str(here/'check-service-startup251.py'))['verify_storage']
        for ordered in (False, True):
            count = 10752 if ordered else 14336
            marker = ['ordered'] if ordered else []
            rows = [['storage251', phase, '35413', '125', '0', '0', '12288', str(count)] + marker
                    for phase in ('init', 'dispose')]
            verify('fixture', rows, 59271, True, True, ordered)
            for bad in (rows[:1], rows[::-1], [r[:7]+['500']+r[8:] for r in rows],
                        [rows[0], rows[1][:7]+['1']+rows[1][8:]]):
                self.assertRaises(ValueError, verify, 'invalid', bad, 59271, True, True, ordered)
            self.assertRaises(ValueError, verify, 'cross', rows, 59271, True, True, not ordered)

    def test_drawing_values(self):
        read = runpy.run_path(str(here/'check-service-startup251.py'))['drawing_values']
        absent = 'drawing251 unregistered possible=249'
        self.assertIsNone(read(absent+'\r\n'))
        for extra in (absent, 'drawing251 created=0 possible=249'):
            self.assertRaises(ValueError, read, absent+'\n'+extra)
        self.assertRaises(ValueError, read, absent+' junk')
        for n in (0, 1, 141, 249):
            event = f'drawing251 created={n} possible=249'
            self.assertEqual(read(event+'\r\n'), n)
            self.assertRaises(ValueError, read, event+'\n'+event)
        for bad in ('', 'drawing251 created=-1 possible=249', 'drawing251 created=250 possible=249',
                    'drawing251 created=1 possible=248', 'drawing251 created=1 possible=249 junk'):
            self.assertRaises(ValueError, read, bad)

    def test_edit_defaults(self):
        read = runpy.run_path(str(here/'check-service-startup251.py'))['package_values']
        tag = 'editdefaults251'
        drawing = 'drawing251 created=141 possible=249\n'
        absent = tag+' unregistered possible=60'
        self.assertIsNone(read(drawing+absent, tag, 60))
        for n in (0, 3, 59, 60):
            event = f'{tag} created={n} possible=60'
            self.assertEqual(read(drawing+event+'\r\n', tag, 60), n)
            for bad in (event, absent):
                self.assertRaises(ValueError, read, event+'\n'+bad, tag, 60)
        for bad in ('', 'created=-1 possible=60', 'created=61 possible=60',
                    'created=1 possible=61', 'unregistered possible=249', 'created=1 possible=60x'):
            self.assertRaises(ValueError, read, drawing+tag+' '+bad, tag, 60)
        self.assertRaises(ValueError, read, drawing, tag, 60)

    def test_prelaunch(self):
        read = runpy.run_path(str(here/'check-service-startup251.py'))['launch_context']
        pages = 'available251 4096 4096 177'
        first = 'watch251 1'
        msg = 'messages251 source=1'
        def parse(*rows):
            return read('\r\n'.join(rows), 16)

        self.assertEqual(parse(pages, first, msg, msg), (16384, 708, 2))
        for changes in ('4096 4100 0', '8192 2048 2049', '4096 4096 -1',
                        '3072 100 2', '0 100 0', '4096 x 1', '8192 2048 1 extra'):
            self.assertRaises(ValueError, parse, 'available251 '+changes, first, msg)
        for rows in ((first, msg), (first, pages, msg), (pages, pages, first, msg),
                     (pages, first), (pages, first, msg, 'messages251 source=0'),
                     (pages, first, 'messages251 junk'), (pages, msg)):
            self.assertRaises(ValueError, parse, *rows)


class Discovery(unittest.TestCase):
    inventory = dict(Filter=243, Types=185)
    row = b'discovery251 filters=243 types=185 reuse=3 expanded=2 direct=0\r\n'
    extra = b'discovery251 indexed=428\r\n'

    def read(self, data):
        return use['events'](data, self.inventory)

    def test_summary(self):
        self.assertEqual(self.read(self.row+self.extra), (243,185,428,3,2,0,426))
        self.assertEqual(self.read(self.row), (243,185,0,3,2,0,426))
        self.assertEqual(self.read(b'discovery251 filters=0 types=0 reuse=0 expanded=0 direct=1'),
                         (0,0,0,0,0,1,0))

    def test_reject(self):
        row = self.row
        for log in (b'', self.extra, row+row, row+self.extra*2, row+b'discovery251 other',
                    row.replace(b'243', b'244'), row.replace(b'185', b'186'),
                    row.replace(b'expanded=2', b'expanded=429'), row.replace(b'direct=0', b'direct=1'),
                    row+b'discovery251 indexed=429', row.replace(b'3 ', b'-1 ')):
            with self.subTest(log=log):
                self.assertRaises(ValueError, self.read, log)

    def test_system(self):
        def encoded(tail):
            data = (b'0 '*19+b'10 20 70\n'+b'1 '*19+tail+b'\n')
            body = b''.join(binascii.b2a_uu(data[i:i+45]) for i in range(0,len(data),45))
            return b'begin 600 calc-test.vmstat\n'+body+b' \nend\n'
        log = encoded(b'1 2 97')
        read = use['system']
        self.assertEqual(read(log, 'calc', 'open'), [[1]*19+[1,2,97]])
        for blob in (log[:-6], log+log, log.replace(b'calc-test', b'calc-again'),
                     encoded(b'2 3'), encoded(b'1 2 100'), encoded(b'-1 2 99')):
            with self.subTest(log=blob):
                self.assertRaises(ValueError, read, blob, 'calc', 'open')


class Requests(unittest.TestCase):
    def setUp(self):
        self.blocks = {512: ('a', 0), 1024: ('a', 512), 1536: ('b', 0)}
        self.last, self.w, self.g = {}, Counter(), Counter()

    def read(self, offset, size, pos):
        width['record'](self.blocks, offset, size, pos, self.last, self.w, self.g)

    def test_markers(self):
        labels = []
        for app, steps in [('calc', 'first formula'), ('writer', 'edit break second'),
                           ('draw', 'select')]:
            names = 'open-start open '+steps+' home down back save open-exit reopen-start reopen'
            if app == 'writer':
                names += ' end'
            labels.extend(app+'-'+key for key in (names+' reopen-exit').split())
        samples = [(name, n) for n, name in enumerate(labels)]
        check = width['checkpoints']
        self.assertEqual(check(samples[:1]+samples)['calc-open-start'], 0)
        for rows in (samples[:-1], samples[:3]+samples[1:], samples[1:], samples[::-1]):
            self.assertRaises(ValueError, check, rows)

    def test_width(self):
        self.read(512, 512, 0)
        self.read(512, 1024, 512)
        self.read(512, 1024, 1536+2**20)
        self.read(1536, 1024, 2560+2**20)
        self.read(1536, 1024, 3584+2**20+64*2**20)
        self.assertEqual(self.w[512, 'first', 'bytes'], 512)
        self.assertEqual(self.w[1024, 'mixed', 'repeat'], 512)
        self.assertEqual(self.w[1024, 'repeat', 'repeat'], 1024)
        self.assertEqual(self.w[1024, 'partial', 'requests'], 2)
        self.assertEqual(self.w[1024, 'partial', 'bytes'], 1024)
        self.assertEqual(self.w[1024, 'partial', 'repeat'], 512)
        self.assertEqual(self.g, {1:512, 4:1024, 0:512})

    def test_reject(self):
        self.read(512, 512, 0)
        for start, size in ((511,512), (512,511), (512,0), (512,512)):
            self.assertRaises(ValueError, self.read, start, size, 0)
        self.blocks[1024] = self.blocks[512]
        self.assertRaises(ValueError, self.read, 512, 1024, 512)


if __name__ == '__main__':
    unittest.main()
