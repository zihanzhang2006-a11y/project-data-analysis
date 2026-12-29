"""Synthetic checks for the opt-in Python runner. Run from the repository root."""
import argparse
import csv
import datetime
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts import run_python as runner


class PythonRunnerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.source = Path(tmp.name) / 'sample.csv'

    def analyze(self, **overrides):
        params = dict(source=self.source, method='paired', sheet=None, id='id',
                      y='post', x=['pre'], n=3)
        params.update(overrides)
        return runner.analyze(argparse.Namespace(**params))

    def test_rejects_csv_misalignment_before_inference(self):
        for raw in ('id,pre,post\nA,5,6,3\nB,8,10,4\nC,7,11,1\n',
                    'id,pre,post\nA,5\n', 'id,pre,post,post\n',
                    'id,pre,post, post \n', 'id,,post\n', 'id,pre,post\nA,5,"6'):
            with self.subTest(raw=raw), self.assertRaises((ValueError, csv.Error)):
                self.source.write_text(raw, encoding='utf8')
                runner.read(self.source, None)

    def test_id_preserves_text_and_checks_whitespace(self):
        self.source.write_text('id,pre,post\n001,5,6\n1,8,10\n"C,D",7,11\n', encoding='utf-8-sig')
        self.assertAlmostEqual(self.analyze()['mean_difference'], 7/3)
        with self.assertRaisesRegex(ValueError, 'sheet'):
            self.analyze(sheet='fictional')
        for second in (' ', ' A '):
            self.source.write_text(f'id,pre,post\nA,5,6\n{second},8,10\nC,7,11\n', encoding='utf8')
            with self.assertRaisesRegex(ValueError, 'ID'):
                self.analyze()

    def test_xlsx_checks_raw_cells_and_reports_sheet(self):
        from openpyxl import Workbook
        self.source = self.source.with_suffix('.xlsx')
        book = Workbook()
        sheet = book.active
        sheet.title = '数据'
        for row in [['id', 'pre', 'post'], ['001', 5, 6], ['1', 8, 10], ['C', 7, 11]]:
            sheet.append(row)
        book.save(self.source)
        self.assertEqual(self.analyze()['sheet'], sheet.title)
        book.create_sheet('other')
        book.save(self.source)
        with self.assertRaisesRegex(ValueError, 'sheet'):
            self.analyze()
        self.assertEqual(self.analyze(sheet=sheet.title)['N'], 3)
        for cell, value, reason in [('C2', '#DIV/0!', 'C2'), ('C2', '=3+3', 'C2'),
                                    ('C2', datetime.date(2026, 1, 1), '日期'),
                                    ('D1', 'post', '重复')]:
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, reason):
                sheet[cell] = value
                book.save(self.source)
                self.analyze(sheet=sheet.title)

    def test_difference_rejects_rounding_noise(self):
        self.source.write_text('id,pre,post\nA,0.1,0.2\nB,0.2,0.3\nC,0.3,0.4\n', encoding='utf8')
        with self.assertRaisesRegex(ValueError, '舍入'):
            self.analyze()

    def test_clean_inputs_across_formats(self):
        import pandas as pd
        import pyreadstat
        df = pd.DataFrame(dict(id=['001', '1', '03', '4'], post=[6, 10, 11, 9], pre=[5, 8, 7, 6]))
        df.to_csv(self.source, index=False)
        df.to_excel(self.source.with_suffix('.xlsx'), index=False)
        df.to_stata(self.source.with_suffix('.dta'), write_index=False)
        pyreadstat.write_sav(df, str(self.source.with_suffix('.sav')))
        for ext in ('.csv', '.xlsx', '.dta', '.sav'):
            with self.subTest(ext=ext):
                self.source = self.source.with_suffix(ext)
                self.assertAlmostEqual(self.analyze(n=4)['mean_difference'], 2.5)
                self.assertAlmostEqual(self.analyze(n=4, method='describe', x=[])['summary']['mean'], 9)
                self.assertAlmostEqual(self.analyze(n=4, method='pearson')['correlation'], 0.7**0.5)
                self.assertAlmostEqual(self.analyze(n=4, method='spearman')['p'], 1/3)
                self.assertAlmostEqual(self.analyze(n=4, method='ols')['r2'], 0.7)

    def test_exact_spearman_and_ties(self):
        for values, p in [([1, 2, 3], 2/6), ([1, 1, 2, 2], 2/6), (range(8), 2/40320)]:
            self.source.write_text('id,pre,post\n' + ''.join(
                f'{i},{v},{v}\n' for i, v in enumerate(values)), encoding='utf8')
            result = self.analyze(method='spearman', n=len(values))
            self.assertAlmostEqual(result['p'], p)
            self.assertIn('精确', result['note'])

    def test_zero_asymptotic_p_requires_review(self):
        self.source.write_text('pre,post\n' + ''.join(f'{i},{i}\n' for i in range(9)), encoding='utf8')
        output = self.source.with_suffix('.json')
        process = subprocess.run([sys.executable, runner.__file__, str(self.source),
                                  str(output), 'spearman', '--y', 'post', '--x', 'pre',
                                  '--approved', '--n', '9'], capture_output=True)
        self.assertNotEqual(process.returncode, 0)
        result = json.loads(output.read_text(encoding='utf8'))
        self.assertEqual(result['status'], '需复核')
        self.assertIn('渐近', result['note'])


if __name__ == '__main__':
    unittest.main()
