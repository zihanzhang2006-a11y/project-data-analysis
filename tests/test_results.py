"""Check stage reports, the private numeric bridge and native failures on synthetic data."""
import json
import os
import subprocess
from pathlib import Path
import sys
import tempfile
import unittest
from argparse import Namespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import run_native
import stage
import threshold
import explore
from stage_result import write_stage
from examples.native_demo import check


class ResultTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.data = dict(title='配对差 <x>', source='模拟，11 对', key=True,
                         verified=True, test='two_sided_t_zero', adjusted=False,
                         alpha=.05, b=0, se=1, df=10, p=1)

    def test_invalid_summary_stops_before_writing(self):
        out = self.root/'invalid'
        for change in (dict(p=False), dict(p=0), dict(key='true'), dict(verified=1),
                       dict(b=True), dict(se=0), dict(test='typo'), dict(title=' '),
                       dict(p=.03), dict(df=0), dict(source=''), dict(p=float('nan')),
                       dict(b=9, df=1000, p=1e-14), dict(adjusted=None)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                write_stage(self.data | change, out)
            self.assertFalse(out.exists())

    def test_routine_results_never_create_teaching_files(self):
        out = self.root/'stage'
        self.assertEqual(write_stage(self.data, out), 'A')
        self.assertEqual([f.name for f in out.iterdir()], ['A-original.html'])
        observed = (out/'A-original.html').read_text(encoding='utf8')
        self.assertIn('&lt;x&gt;', observed)
        self.assertIn('未达到', observed)
        self.assertIn('置信区间', observed)
        self.assertNotIn('0.04', observed)
        with self.assertRaises(FileExistsError):
            write_stage(self.data, out)
        high = self.root/'high'
        self.assertEqual(write_stage(self.data | dict(b=2, se=(3/14)**.5, df=7,
                                                   p=.0034780842650027795), high), 'A')
        self.assertEqual([f.name for f in high.iterdir()], ['A-original.html'])
        self.assertIn('0.905392', (high/'A-original.html').read_text(encoding='utf8'))

    def test_opt_in_only_and_no_project_parameters(self):
        out = self.root/'disabled'
        with self.assertRaises(ValueError):
            threshold.write_lesson(out)
        with self.assertRaises(ValueError):
            explore.demo(out)
        for prog, args in [('threshold.py', []),
                           ('threshold.py', ['--synthetic']),
                           ('threshold.py', ['--synthetic-demo', '--b', '2', '--se', '1', '--df', '7']),
                           ('threshold.py', ['--synthetic-demo', '--target', '.04']),
                           ('threshold.py', ['--synthetic-demo', 'sample.csv']),
                           ('explore.py', ['demo']),
                           ('explore.py', ['demo', '--synthetic-demo', 'sample.csv'])]:
            with self.subTest(args=args):
                cmd = [sys.executable, ROOT/'scripts'/prog, *args, out]
                self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
                self.assertFalse(out.exists())

    def test_fixed_synthetic_example(self):
        from scipy.stats import ttest_1samp
        out = self.root/'lesson'
        cmd = [sys.executable, ROOT/'scripts/threshold.py', '--synthetic-demo', out]
        subprocess.run(cmd, check=True, capture_output=True)
        data = json.loads((out/'synthetic.json').read_text(encoding='utf8'))
        self.assertEqual(data['differences'], list(range(-4, 5)))
        self.assertEqual(len(data['rows']), 61)
        self.assertEqual(data['rows'][30][:2], [0, 1])
        for shift, prob, low, high in data['rows']:
            result = ttest_1samp([d+shift for d in data['differences']], 0)
            self.assertAlmostEqual(prob, result.pvalue)
            self.assertAlmostEqual(low, result.confidence_interval().low)
            self.assertAlmostEqual(high, result.confidence_interval().high)
        self.assertIn('合成数据教学', (out/'synthetic.html').read_text(encoding='utf8'))
        self.assertIn('SYNTHETIC_P', (out/'synthetic.do').read_text(encoding='utf8'))
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)

    def test_selection_demo_is_separate(self):
        import csv
        out = self.root/'synthetic.csv'
        cmd = [sys.executable, ROOT/'scripts/explore.py', 'demo', '--synthetic-demo', out]
        subprocess.run(cmd, check=True, capture_output=True)
        with out.open(encoding='utf-8-sig', newline='') as f:
            self.assertIn('合成教学', next(f))
            self.assertEqual(sum(1 for _ in csv.reader(f)), 5000)

    def test_precision_and_adjustment(self):
        for i, p in enumerate((.049999999, .05, .050000001)):
            out = self.root/str(i)
            kind = write_stage(self.data | dict(adjusted=True, test='other', p=p), out)
            self.assertEqual(kind, 'A')
            html = (out/'A-original.html').read_text(encoding='utf8')
            self.assertIn('校正后 p＝' + str(p) + '，', html)
            self.assertEqual([f.name for f in out.iterdir()], ['A-original.html'])
        self.assertEqual(write_stage(self.data | dict(key=False), self.root/'nonkey'), 'A')

    def test_private_subset(self):
        import pandas as pd
        import pyreadstat
        from contextlib import chdir
        with chdir(self.root):
            src, dest = Path('source.sav'), Path('subset.dta')
            frame = pd.DataFrame({'x': [1., 2., None], 'unused': ['A','B','C']})
            pyreadstat.write_sav(frame, str(src))
            before = src.read_bytes()
            result = stage.stage(src, dest, ['x'])
            self.assertEqual(result['checked_cells'], 3)
            self.assertEqual(src.read_bytes(), before)
            self.assertEqual(pd.read_stata(dest).columns.tolist(), ['x'])
            if os.name == 'posix':
                self.assertEqual(dest.stat().st_mode & 0o077, 0)
            with self.assertRaises(FileExistsError):
                stage.stage(src, dest, ['x'])
            with self.assertRaises(ValueError):
                stage.stage(src, Path('../outside.dta'), ['x'])
            pyreadstat.write_sav(frame, str(src), missing_ranges={'x':[2.]})
            with self.assertRaises(ValueError):
                stage.stage(src, Path('new.dta'), ['x'])
            self.assertFalse(Path('new.dta').exists())

    def test_native_failure_does_not_create_empty_log(self):
        args = Namespace(engine='stata', source=ROOT/'examples/paired.do', log=self.root/'run.txt',
                         config=None, timeout=4, expect=['diff'])
        with patch.object(run_native, 'native', return_value={}), \
             patch.object(run_native, 'execute', side_effect=RuntimeError('no connection')):
            with self.assertRaises(RuntimeError):
                run_native.main(args)
            self.assertFalse(args.log.exists())
            args.timeout = float('nan')
            with self.assertRaises(ValueError):
                run_native.main(args)

    def test_native_output_guard(self):
        for bad in (dict(success=False), dict(success=True, data=dict(stdout='ok', rc=False)),
                    dict(success=False, error=dict(message='Path is outside the allowed project'))):
            with self.assertRaises(ValueError):
                run_native.decode_stata(json.dumps(bad))
        raw = json.dumps(dict(success=True, data=dict(rc=0, stdout='N=8', truncated=True)))
        self.assertTrue(run_native.audit(run_native.decode_stata(raw), ['N=8']))
        text = 'Pair 1 post 13.88 8\nPair 1 post - pre 2 1.309 .463 .905 3.095 4.320 7 .003'
        self.assertIn('PASS', check(text, 'spss'))
        for wrong in (text.replace('.003', '.03'), text.replace('88 8', '88 9'), text+'\n'+text):
            with self.assertRaises(ValueError):
                check(wrong, 'spss')


if __name__ == '__main__':
    unittest.main()
