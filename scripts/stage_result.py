"""Render a verified result. This entry point never runs a teaching example."""
import argparse
import html
import json
import math
from pathlib import Path

STYLE = """<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{font:17px/1.7 system-ui;color:#162f3e;max-width:740px;padding:5%;margin:auto}
h1{font-size:1.6em;line-height:1.4}header{border-top:5px solid #177267;padding:10px 0;
color:#177267;font-weight:700}article{padding:18px;border-radius:14px;background:#edf5f5;
margin:15px 0}small{color:#496174}</style>"""


def fmt(v, alpha):
    short = f'{v:.6g}'
    if (float(short) < alpha) != (v < alpha) or (float(short) == alpha) != (v == alpha):
        return str(v)
    return short


def number(value, field):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f'{field} 须为有限数值')
    return float(value)


def check_t(data, p, alpha):
    from scipy.stats import t
    b, se, df = (number(data.get(k), k) for k in ('b', 'se', 'df'))
    if se <= 0 or df <= 0:
        raise ValueError('标准误和自由度须为正数')
    calculated = 2 * t.sf(abs(b / se), df)
    if not math.isclose(calculated, p, rel_tol=1e-6) or (calculated < alpha) != (p < alpha):
        raise ValueError('系数、标准误、自由度与 p 不匹配，检查精度或检验类型')
    width = t.isf(alpha / 2, df) * se
    lo, hi = b - width, b + width
    if not (math.isfinite(lo) and math.isfinite(hi) and lo < b < hi):
        raise ValueError('区间无法可靠计算，请核对数值范围')
    return (f'<p>估计值 {b:.6g}，标准误 {se:.6g}，自由度 {df:g}。'
            f'{100*(1-alpha):g}% 置信区间 [{lo:.6g}, {hi:.6g}]。</p>')


def write_stage(data, dest):
    if not isinstance(data, dict) or data.get('verified') is not True:
        raise ValueError('应先完成结果验收')
    if any(type(data.get(k)) is not bool for k in ('key', 'adjusted')):
        raise ValueError('key 和 adjusted 必须明确为 true 或 false')
    if data.get('test') not in ('two_sided_t_zero', 'other'):
        raise ValueError('请核对检验类型 test')
    if any(not isinstance(data.get(k), str) or not data[k].strip() for k in ('title', 'source')):
        raise ValueError('标题与结果来源不能为空')
    alpha = number(data.get('alpha', .05), 'alpha')
    if not 0 < alpha < 1:
        raise ValueError('无效阈值')
    p = number(data.get('p'), 'p')
    if not 0 < p <= 1:
        raise ValueError('需要未舍入的 p，显示为 .000 或数值下溢时请回查原始输出')
    extra = ''
    if data['test'] == 'two_sided_t_zero' and not data['adjusted']:
        extra = check_t(data, p, alpha)
    label = '校正后 p' if data['adjusted'] else 'p'
    actual = '达到预设阈值' if p < alpha else '未达到预设阈值，现有证据不足以拒绝原假设'
    out = (f'<!doctype html><html lang="zh-CN">{STYLE}<title>原始结果复核</title>'
           f'<header>常规分析 · 已核验的原始结果</header><h1>{html.escape(data["title"])}</h1>'
           f'<small>{html.escape(data["source"])}</small>'
           f'<article>{label}＝{fmt(p, alpha)}，α＝{alpha}。{actual}。</article>{extra}</html>')
    dest.mkdir(exist_ok=False)
    (dest / 'A-original.html').write_text(out, encoding='utf8')
    return 'A'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('summary', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    try:
        print(write_stage(json.loads(args.summary.read_text(encoding='utf-8-sig')), args.output))
    except (ValueError, OSError, ImportError, ArithmeticError) as exc:
        raise SystemExit(f'原始结果复核未完成，请核查输入、依赖和输出目录。{exc}')
