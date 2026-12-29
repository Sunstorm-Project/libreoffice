# SPDX-License-Identifier: MPL-2.0
"""Regression cases for the SS2 menu trace gates."""
import runpy
import unittest
from pathlib import Path

here = Path(__file__).resolve().parent
audit = runpy.run_path(str(here/'menu-use251.py'))['audit']
entries = [('.uno:FileMenu', 5), ('.uno:EditMenu', 4), ('.uno:ViewMenu', 8)]
file = b'menurows251 reserve first=2 next=7\r\n'
edit = b'menurows251 reserve first=8 next=11\r\n'
view = b'menurows251 reserve first=12 next=20\r\n'
plan = file+edit+view
opened = edit.replace(b'reserve', b'open')


class MenuTrace(unittest.TestCase):
    def test_unused(self):
        self.assertEqual(audit(entries, plan), (3,16,[]))

    def test_once(self):
        self.assertEqual(audit(entries, plan+b'ui251 other\n'+opened, True),
                         (3,16,['.uno:EditMenu']))

    def test_bad_plan(self):
        for raw in [file+edit, edit+view, file+file+view, plan+view, plan+b'menurows251 bad',
                    plan.replace(b'next=20', b'next=21'), plan.replace(b'first=8', b'first=7'),
                    plan.replace(b'next=20', b'next=12'), plan+opened]:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                audit(entries, raw)

    def test_generated_menu(self):
        event = b'stockMenu251 36055\r\n'
        self.assertEqual(audit(entries,event+plan,stock_bytes=36055), (3,16,[]))
        for records in [b'',event*2,b'stockMenu251 42440\n',b'stockMenu251extra 36055\n']:
            with self.subTest(records=records), self.assertRaises(ValueError):
                audit(entries,records+plan,stock_bytes=36055)

    def test_bad_activation(self):
        for raw in [plan, plan+opened*2, file+edit+opened+view,
                    plan+file.replace(b'reserve', b'open'),
                    plan+opened.replace(b'next=11', b'next=12'), plan+opened+file]:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                audit(entries, raw, True)


if __name__ == '__main__':
    unittest.main()
