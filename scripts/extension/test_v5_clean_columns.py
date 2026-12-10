"""C1 input reads and C3 clean reads must not fetch the other audio column."""

import io
import unittest
from unittest.mock import patch

import pyarrow as pa
import pyarrow.parquet as pq

from scripts.v36.val_parquet_stage import InputColumns, read_selected


class AudioColumnsTest(unittest.TestCase):
    def test_selected_rows_and_physical_columns(self):
        table = pa.table(
            {
                "id": ["keep", "other"],
                "input_flac": [b"input1", b"input2"],
                "input_sr": [44100, 44100],
                "gt_flac": [b"clean1", b"clean2"],
                "gt_sr": [44100, 44100],
            }
        )
        file = io.BytesIO()
        pq.write_table(table, file, use_dictionary=False)
        blob = file.getvalue()
        group = pq.read_metadata(io.BytesIO(blob)).row_group(0)
        intervals = {
            col.path_in_schema: (
                col.data_page_offset,
                col.data_page_offset + col.total_compressed_size,
            )
            for col in (group.column(i) for i in range(group.num_columns))
        }
        for signal, other, args in (
            ("input", "gt", {}),
            ("gt", "input", {"signal": "gt"}),
        ):
            with self.subTest(signal=signal):
                ranges = []

                def request(reader, extent):
                    if extent.startswith("-"):
                        start, end = len(blob) + int(extent), len(blob) - 1
                    else:
                        start, end = map(int, extent.split("-"))
                    ranges.append((start, end + 1))
                    return blob[start : end + 1], f"bytes {start}-{end}/{len(blob)}"

                with patch.object(InputColumns, "request", request):
                    actual = read_selected("fixture", {"keep"}, **args)
                self.assertEqual(
                    actual.to_pylist(),
                    table.select(["id", signal + "_sr", signal + "_flac"])
                    .slice(0, 1)
                    .to_pylist(),
                )
                for key in (other + "_flac", other + "_sr"):
                    lo, hi = intervals[key]
                    self.assertTrue(
                        all(end <= lo or start >= hi for start, end in ranges)
                    )
