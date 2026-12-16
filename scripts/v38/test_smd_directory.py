"""Synthetic metadata checks. Never open a member or read a musical file."""
import struct
import unittest
from unittest.mock import patch
import zipfile
from .smd_directory import FORMATS, catalog_keys, entries, group_counts, match


def page(name):
    markup = name.replace('_', '<wbr>_', 1)
    return (f'<tr><td><samp> {markup} </samp></td>'
            f'<td><audio src="/stereo/{name}.mp3"></audio></td>'
            f'<td><a href="/midi/{name}.mid">mid</a></td>'
            f'<td><a href="/csv/{name}.csv">csv</a></td>'
            f'<td><audio src="/mono/{name}.mp3"></audio></td></tr>')


class DirectoryTests(unittest.TestCase):
    def test_split_cell_and_cross_reference(self):
        key = 'Test_W001_001_20010203-SMD'
        row = page(key)
        self.assertEqual(catalog_keys(row), {key})
        for broken in (row + row, row.replace(key + '.mid', 'other.mid'), row[:-5]):
            with self.assertRaises(ValueError):
                catalog_keys(broken)

    def test_performer_and_date_do_not_define_the_same_partition(self):
        values = group_counts(['Test_W001-01_001_20010203-SMD', 'Test_W001-02_001_20010203-SMD',
                               'Test_W002_002_20010203-SMD', 'Test_W003_001_20010204-SMD'])
        self.assertEqual(values['performer'], [3, 1])
        self.assertEqual(values['recording_date'], [3, 1])
        self.assertEqual(values['performer_and_date'], [2, 1, 1])
        self.assertEqual(values['composer_and_work_field'], [1] * 4)
        for bad in ('Test_W001_001_20010230-SMD', 'Test_W001_00_20010101-SMD'):
            with self.assertRaises(ValueError):
                group_counts([bad])

    def test_same_count_different_names(self):
        base = 'Test_W001_001_20010203-SMD'
        rows = [(f + '/', 0, 0, 0, 0) for f in FORMATS]
        rows.extend((f + '/' + base + ext, 7, 1, 3, 0) for f,ext in FORMATS.items())
        self.assertEqual(match(rows, {base})['distinct_names'], 1)
        altered = rows[:-1] + [(rows[-1][0].replace('W001', 'W002'), *rows[-1][1:])]
        for bad in (altered, rows[:-1], rows + [rows[-1]], rows[1:]):
            with self.assertRaises(ValueError):
                match(bad, {base})

    def test_directory_only(self):
        # Construct an isolated ZIP index in memory, with no corresponding file body.
        path = b'csv/mock.csv'
        header = struct.pack('<4s6H3L5H2L', b'PK\x01\x02', 0x0314, 20, 0, 8, 0, 0, 99, 10, 15,
                             len(path), 0, 0, 0, 0, 0o100644 << 16, 0)
        directory = header + path
        footer = struct.pack('<4s4H2LH', b'PK\x05\x06', 0, 0, 1, 1, len(directory), 128, 0)
        raw = directory + footer
        with patch.object(zipfile.ZipFile, 'open', side_effect=AssertionError('opened a member')):
            self.assertEqual(entries(raw, 128 + len(raw)), [('csv/mock.csv', 99, 10, 15, 0)])
        for malformed in (raw[:-1], raw + b'X', raw.replace(b'csv/', b'../x'), raw[1:],
                          raw.replace(header[:4], b'ZBAD'), raw[:8] + b'\x01' + raw[9:]):
            with self.assertRaises(ValueError):
                entries(malformed, 128 + len(raw))
        with self.assertRaises(ValueError):
            entries(raw, 127 + len(raw))
