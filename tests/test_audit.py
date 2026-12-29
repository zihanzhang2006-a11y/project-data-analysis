"""Synthetic log, comparison and archive regressions. Standard library only."""
import contextlib
import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
from audit import audit
from reconcile import classify, compare


class LogTests(unittest.TestCase):
    def test_mixed_log_reports_every_distinct_issue(self):
        lines = ['convergence not achieved', 'Warning message: bad model',
                 'Error: invalid syntax', 'No valid observations', '> 错误 123',
                 '未能收敛', 'r(459);', '警告：测试', 'Warning no usable cases']
        log = '\ufeff' + '\r\n'.join(lines + [lines[0], 'N=15'])
        issues = audit(log, ['^N=15$'])
        self.assertEqual(issues, [f'第 {n} 行需检查 {s}' for n, s in enumerate(lines, 1)])

    def test_windows_logs_and_numeric_errors(self):
        for line in ('Error 123: bad file', '错误 123：无法读取文件'):
            self.assertEqual(audit('N=15\r\n'+line, ['^N=15$']), ['第 2 行需检查 '+line])

    def test_table_headers_are_not_warnings(self):
        self.assertEqual(audit('Error SS\nError  12.50  4  3.125\nStandard Error\nN=15', ['N=15']), [])
        self.assertTrue(audit('N=15', ['N=15', '^Coefficient']))
        for required in ([], [''], ['.*'], ['(']):
            with self.assertRaises(ValueError):
                audit('N=15', required)


class ComparisonTests(unittest.TestCase):
    header = '指标,类型,旧口径,新口径,旧值,复算值'
    row = '表1,小数,A,A,-0.500,-0.5001'

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.source = Path(folder.name) / 'input.csv'
        self.dest = self.source.with_name('out.csv')

    def test_precision_and_boundary(self):
        cases = [('0.5', '复算精度不足'), ('0.5000', '一致'), ('0.5005', '舍入边界待核'),
                 ('0.5004', '原精度一致'), ('0.50051', '不一致'), ('+5.000e-1', '一致')]
        for value, status in cases:
            row = dict(旧值='0.500', 复算值=value, 类型='小数', 旧口径='A', 新口径='A')
            self.assertEqual(classify(row), status, value)
            self.assertEqual(classify(row | {'新口径': 'B'}), '口径待核')

    def test_invalid_csv_never_leaves_partial_output(self):
        h, r = self.header, self.row
        for source in [f'{h},旧值\n{r},0.111', f'{h},\n{r},备注', f'{h},判定\n{r},一致',
                       f'{h}\n{r}\n表2,小数,A,A,2', f'{h}\n{r}\n表2,整数,A,A,1,1,1',
                       f'{h}\n{r}\n{r}', f'{h},备注\n{r},  =1+1', f'{h},@X\n{r},0',
                       f'{h},备注\n{r},\t＋1+2', f'{h}\n表1,小数,A,A,NaN,1']:
            self.source.write_text(source, encoding='utf8')
            with self.assertRaises(ValueError, msg=source):
                compare(self.source, self.dest)
            self.assertFalse(self.dest.exists())

    def test_extra_column_and_signed_numbers(self):
        self.source.write_text(f'{self.header},备注\n{self.row},"标签,示例"', encoding='utf-8-sig')
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(compare(self.source, self.dest), 0)
            with self.assertRaises(FileExistsError):
                compare(self.source, self.dest)
        with self.dest.open(encoding='utf-8-sig', newline='') as stream:
            row = next(csv.DictReader(stream))
        self.assertEqual((row['旧值'], row['备注'], row['判定']), ('-0.500', '标签,示例', '原精度一致'))


class ManifestTests(unittest.TestCase):
    def command(self, action, ok=True):
        result = subprocess.run([sys.executable, '-B', SCRIPTS / 'project.py', action, self.root],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        self.assertNotIn('Traceback', result.stderr)

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name) / 'study'
        self.index = self.root / 'manifest.json'
        self.command('init')
        self.command('seal')
        self.data = json.loads(self.index.read_text(encoding='utf8'))

    def test_compatible_and_detects_changes(self):
        self.command('verify')
        self.index.write_text(json.dumps(self.data | {'skill': '2.4'}), encoding='utf8')
        self.command('verify')
        (self.root / 'extra.txt').write_text('extra', encoding='utf8')
        self.command('verify', False)

    def test_invalid_manifest_cannot_verify(self):
        for digest in (None, 42, 'missing', 'x' * 64):
            self.data['sha256']['absent.txt'] = digest
            self.index.write_text(json.dumps(self.data), encoding='utf8')
            self.command('verify', False)
        del self.data['sha256']['absent.txt']
        self.index.write_text('{"sha256":{},' + json.dumps(self.data)[1:], encoding='utf8')
        self.command('verify', False)
        self.index.unlink()
        self.command('verify', False)


if __name__ == '__main__':
    unittest.main()
