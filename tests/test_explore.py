"""Synthetic tests for full-family comparisons. No native engine is required."""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from explore import collect, holm
from run_native import split_models

GUIDE = (ROOT / 'references/explore.md').read_text(encoding='utf8')


def example(language):
    return GUIDE.split('```' + language + '\n', 1)[1].split('```', 1)[0].strip()


PLAN = json.loads(example('json'))
FIRST, SECOND = example('text').splitlines()


class ExploreTests(unittest.TestCase):
    def test_guide_stata_template(self):
        blocks = split_models(example('stata'))
        self.assertEqual(len(blocks), 2)
        for spec, block in zip(PLAN, blocks):
            self.assertIn('level(95)', block)
            self.assertIn('EXPLORE ' + spec['key'] + ' ', block)

    def test_plan_order_and_holm(self):
        rows = collect(PLAN, SECOND + '\n. display "EXPLORE A01"\n' + FIRST)
        self.assertEqual([r[0] for r in rows], ['A01', 'A02'])
        self.assertAlmostEqual(rows[0][8], 0.0278068950269972)
        self.assertAlmostEqual(rows[0][9], 0.0556137900539944)
        self.assertEqual(rows[0][-1], '仅原始p低于0.05')
        self.assertEqual(rows[1][4], -1)
        self.assertEqual(rows[1][8], rows[1][9])
        self.assertEqual(holm([.03, .01, .01, .9]), [.06, .04, .04, .9])

    def test_boundary_and_negative_effect(self):
        row = collect(PLAN[:1], 'EXPLORE A01 23 -1.96 1 -3.92 0 .05')[0]
        self.assertEqual(row[-1], '未低于0.05')
        row = collect(PLAN[:1], 'EXPLORE A01 49 -3 1 -4.96 -1.04 2.7e-3')[0]
        self.assertEqual(row[-1], '校正后仍低于0.05')

    def test_conflicting_or_broken_estimates(self):
        for values in ('0 1 -1.96 1.96 .001', '0 1 -1.96 1.96 .000',
                       '0 1 0 0 .03', '3 1 1.04 4.96 .3', '2 1 0 4 .0499',
                       '2 1 0 4 .0501', '3 1 1 5 0', '2 0 1 3 .01',
                       '3 1 1 2 .01', '0 1 -2 2 1.1', '1 1 -1 3 nan',
                       'inf 1 0 2 1', '0 1 -2 2 1 extra', '0 1 -2 2', '0 1 -2 2 .1_1'):
            with self.subTest(values=values), self.assertRaises(ValueError):
                collect(PLAN[:1], 'EXPLORE A01 100 ' + values)

    def test_missing_duplicate_extra_and_malformed(self):
        for result in ('', FIRST, FIRST + '\n' + SECOND + '\n  ' + SECOND.replace(' ', '\t'),
                       FIRST + '\n' + SECOND.replace('A02', 'A03'),
                       FIRST + '\n' + SECOND.replace('80', '0'),
                       FIRST + '\n' + SECOND + '\n  EXPLORE'):
            with self.subTest(result=result), self.assertRaises(ValueError):
                collect(PLAN, result)

    def test_invalid_plan(self):
        invalid = [None, [], {}, [{}], [PLAN[0], PLAN[0]],
                   [PLAN[0], dict(PLAN[0], key='A02', outcome=' 服务评分 ')],
                   [dict(PLAN[0], key='=cmd'), PLAN[1]]]
        for value in ('', None, True, '  =1', '+1', '-1', '@name', '＝1', '\tname',
                      'sample\nlabel', '\ufeff=1', '\u200b=1'):
            for field in ('outcome', 'group'):
                invalid.append([dict(PLAN[0], **{field: value}), PLAN[1]])
        for plan in invalid:
            with self.subTest(plan=plan), self.assertRaises(ValueError):
                collect(plan, example('text'))

    def test_cli_bom_tabs_and_failed_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            command = [sys.executable, '-B', str(ROOT / 'scripts/explore.py'),
                       'compare', 'plan.json', 'results.txt', 'comparison.csv']
            plan = folder / 'plan.json'
            log = folder / 'results.txt'
            dest = folder / 'comparison.csv'

            def run(expected):
                p = subprocess.run(command, cwd=folder, capture_output=True)
                self.assertEqual(p.returncode == 0, expected, p.stderr)
                self.assertNotIn(b'Traceback', p.stderr)

            plan.write_text(example('json').replace('"key"', '"key":"X","key"'), encoding='utf-8-sig')
            log.write_text(example('text'), encoding='utf-8-sig')
            run(False)
            self.assertFalse(dest.exists())
            plan.write_text(example('json'), encoding='utf-8-sig')
            log.write_text('r(2000);\n' + example('text'), encoding='utf-8-sig')
            run(False)
            self.assertFalse(dest.exists())
            log.write_text('  ' + example('text').replace(' ', '\t'), encoding='utf-8-sig')
            run(True)
            with dest.open(encoding='utf-8-sig', newline='') as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]['人群'], '全样本')
            self.assertAlmostEqual(float(rows[0]['Holm校正p']), .0556137900539944)
            before = dest.read_bytes()
            run(False)
            self.assertEqual(before, dest.read_bytes())


if __name__ == '__main__':
    unittest.main()
