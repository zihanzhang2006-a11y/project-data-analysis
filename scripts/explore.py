"""Compare an entire planned family, or demonstrate selection on synthetic data."""
import argparse
import csv
import json
import math
import re
import unicodedata
from pathlib import Path


KEY = re.compile(r'[A-Za-z][A-Za-z0-9_]*')
NUMBER = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?')
MARKER = r'^[ \t]*EXPLORE[ \t]+'


def holm(ps):
    if not ps or not all(0 <= v <= 1 for v in ps):
        raise ValueError('p 值必须在 0 到 1 之间')
    out = [1.0] * len(ps)
    top = 0
    for rank, i in enumerate(sorted(range(len(ps)), key=ps.__getitem__)):
        top = max(top, min(1., (len(ps) - rank) * ps[i]))
        out[i] = top
    return out


def unique_fields(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError('计划 JSON 中存在重复字段')
    return obj


def label(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('指标和人群须为非空文本')
    if any(unicodedata.category(c) in ('Cc', 'Cf', 'Cs', 'Zl', 'Zp') for c in value):
        raise ValueError('标签不能含控制符、隐藏字符或换行')
    text = value.strip()
    if unicodedata.normalize('NFKC', text).startswith(('=', '+', '-', '@')):
        raise ValueError('请改用普通文本标签，避免表格将其识别为公式')
    return text


def read_plan(plan):
    if not isinstance(plan, list) or not plan:
        raise ValueError('计划须为非空 JSON 数组')
    specs = {}
    combinations = set()
    for i, item in enumerate(plan, 1):
        if not isinstance(item, dict) or not {'key', 'outcome', 'group'} <= item.keys():
            raise ValueError(f'计划第 {i} 行须包含 key、outcome、group')
        key = item['key']
        if not isinstance(key, str) or not KEY.fullmatch(key) or key in specs:
            raise ValueError(f'计划第 {i} 行编号无效或重复')
        pair = (label(item['outcome']), label(item['group']))
        if pair in combinations:
            raise ValueError('指标与人群组合重复，须明确区分口径')
        combinations.add(pair)
        specs[key] = pair
    return specs


def parse_row(fields, line_no):
    if len(fields) != 8 or fields[0] != 'EXPLORE' or not KEY.fullmatch(fields[1]):
        raise ValueError(f'第 {line_no} 行结果格式错误，请检查编号、字段数量和换行')
    _, key, n, *values = fields
    if not re.fullmatch(r'[0-9]+', n) or int(n) < 2:
        raise ValueError(f'{key} 的 N 须为至少 2 的整数')
    if not all(NUMBER.fullmatch(v) for v in values):
        raise ValueError(f'{key} 含无效数字，请提取未舍入数值')
    b, se, lo, hi, p = map(float, values)
    if not all(map(math.isfinite, (b, se, lo, hi, p))) or se <= 0 or not lo < b < hi:
        raise ValueError(f'{key} 的估计值、标准误或区间异常')
    if not 0 < p <= 1:
        raise ValueError(f'{key} 的 p 值须大于 0 且不超过 1，请核查显示精度或数值下溢')
    # This screen applies only to matching two-sided tests and ordinary 95% CIs.
    excludes_zero = lo > 0 or hi < 0
    touches_zero = lo == 0 or hi == 0
    if (p < .05) != excludes_zero or (p == .05) != touches_zero:
        raise ValueError(f'{key} 的双侧 p 与单项 95% 区间不一致，请复核精度及检验口径')
    return key, [int(n), b, se, lo, hi, p]


def collect(plan, log):
    specs = read_plan(plan)
    rows = {}
    for line_no, line in enumerate(log.removeprefix('\ufeff').splitlines(), 1):
        if not re.match(r'^[ \t]*EXPLORE\b', line, re.I):
            continue
        key, row = parse_row(line.split(), line_no)
        if key in rows:
            raise ValueError('重复输出 ' + key)
        rows[key] = row
    if rows.keys() != specs.keys():
        raise ValueError('输出与计划不符，停止汇总 ' + str(sorted(rows.keys() ^ specs.keys())))
    adj = holm([rows[k][-1] for k in specs])
    table = []
    for (key, pair), q in zip(specs.items(), adj):
        p = rows[key][-1]
        flag = '校正后仍低于0.05' if q < .05 else '仅原始p低于0.05' if p < .05 else '未低于0.05'
        table.append([key, *pair, *rows[key], q, flag])
    return table


def export(path, header, rows):
    with path.open('x', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def demo(dest, *, synthetic_demo=False):
    if synthetic_demo is not True:
        raise ValueError('请先明确选择合成数据教学')
    # No user input. One fixed synthetic series per replication, true mean zero.
    import numpy as np
    from scipy.stats import t
    rng=np.random.default_rng(230)
    x=rng.standard_normal((5000,40))
    def pvalue(total,sq,n):
        var=(sq-total**2/n)/(n-1)
        return 2*t.sf(abs(total/np.sqrt(var*n)),n-1)
    a=x.sum(1)
    b=(x*x).sum(1)
    base=pvalue(a,b,40)
    loo=pvalue(a[:,None]-x,b[:,None]-x*x,39)
    low=loo.min(1)
    export(dest,['合成教学轮次','完整样本p','逐一排除后的最小p','逐一排除后的最大p','仅筛选后低于阈值'],
           ((i+1,base[i],low[i],loo[i].max(),int(base[i]>=.05 and low[i]<.05)) for i in range(len(x))))
    print('5000 次零效应模拟，全样本低于阈值、任一排除后低于阈值、新增跨线的次数',
          int((base<.05).sum()),int((low<.05).sum()),int(((base>=.05)&(low<.05)).sum()))


def compare(plan_path, log_path, output):
    from audit import audit
    plan = json.loads(plan_path.read_text(encoding='utf-8-sig'), object_pairs_hook=unique_fields)
    log = log_path.read_text(encoding='utf-8-sig')
    alerts = audit(log, [MARKER])
    if alerts:
        raise ValueError('\n'.join(alerts))
    rows = collect(plan, log)
    export(output, ['编号', '因变量', '人群', '有效N', '系数', '标准误', '单项95%下限',
                    '单项95%上限', '原始p', 'Holm校正p', '事后探索状态'], rows)
    print('总数、原始低于0.05、校正后低于0.05', len(rows),
          sum(r[8] < .05 for r in rows), sum(r[9] < .05 for r in rows))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    modes = parser.add_subparsers(dest='mode', required=True)
    for name, args in [('compare', ['plan', 'log', 'output']), ('demo', ['output'])]:
        sub = modes.add_parser(name, allow_abbrev=False)
        if name == 'demo':
            sub.add_argument('--synthetic-demo', action='store_true', required=True,
                             help='仅在用户主动选择合成数据教学后使用')
        for arg in args:
            sub.add_argument(arg, type=Path)
    a = parser.parse_args()
    try:
        if a.mode == 'demo':
            demo(a.output, synthetic_demo=a.synthetic_demo)
        else:
            import sys
            sys.dont_write_bytecode = True
            compare(a.plan, a.log, a.output)
    except (ValueError, OSError, ImportError) as exc:
        raise SystemExit(f'探索未完成，请核查输入与输出路径。{exc}')
