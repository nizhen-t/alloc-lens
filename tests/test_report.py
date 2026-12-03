import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from allocinfo_report.report import parse_ioctl


class ReportTest(unittest.TestCase):
    def test_ioctl_fixture_is_valid(self):
        source = (ROOT / 'tests/fixtures/guest-allocinfo-ioctl-sample.json').read_text()
        data = parse_ioctl(source, {})
        self.assertEqual(data['version'], 'ioctl')
        self.assertEqual(len(data['rows']), 100)
        self.assertEqual(sum(int(row['size']) for row in data['rows']), 98793600)
        self.assertEqual(sum(row['flagged'] for row in data['rows']), 0)

    def test_report_contains_ui_and_embedded_data(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'demo.html'
            subprocess.run([
                sys.executable, str(ROOT / 'src/allocinfo_report/report.py'),
                str(ROOT / 'tests/fixtures/guest-allocinfo-ioctl-sample.json'),
                '-o', str(output),
            ], check=True)
            html = output.read_text()
        self.assertIn('<title>AllocLens</title>', html)
        self.assertIn('A visual lens for Linux kernel Memory Allocation Profiling.', html)
        self.assertIn('const ROWS = DATA.rows.map', html)
        embedded = json.loads(html.split('const DATA = ', 1)[1].split(';\nconst ROWS', 1)[0])
        self.assertEqual(embedded['format'], 'allocinfo-ioctl-v1')
        self.assertEqual(len(embedded['rows']), 100)


if __name__ == '__main__':
    unittest.main()
