"""Opt-in teaching demonstration with fixed synthetic data. No data inputs."""
import argparse
import json
import math
from pathlib import Path
from statistics import stdev

DIFFERENCES = tuple(range(-4, 5))


def lesson():
    from scipy.stats import t
    n = len(DIFFERENCES)
    se = stdev(DIFFERENCES) / math.sqrt(n)
    half = float(t.isf(.025, n-1)) * se
    rows = []
    # Symmetric grid chosen in score units, independent of test outcomes.
    for i in range(-30, 31):
        shift = i / 10
        p = float(2 * t.sf(abs(shift/se), n-1))
        rows.append([shift, p, shift-half, shift+half])
    return dict(source='内置合成数据，仅供教学', differences=DIFFERENCES, df=n-1,
                se=se, columns=['mean_difference', 'two_sided_p', 'lower95', 'upper95'], rows=rows)


def render(data):
    return """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>合成数据教学 | 配对差与不确定性</title>
<style>
body{max-width:700px;margin:5vh auto;padding:0 5%;font:17px/1.7 system-ui;color:#123542}
header{border-top:5px solid #177267;color:#096e60;font-weight:700;padding-top:12px}
h1{font-size:1.65em;line-height:1.35}article{background:#edf6f4;border-radius:14px;padding:20px}
input{width:100%;accent-color:#116b67}output{display:block;font-weight:650;font-variant-numeric:tabular-nums}
button{color:#135950;border:1px solid #116b67;background:white;border-radius:8px;padding:7px 14px;font:inherit}
</style><header>合成数据教学 · 与任何研究项目无关</header>
<h1>当平均差变化时，区间和 p 值怎么变？</h1>
<p>9 个虚构的配对差从 −4 到 +4 各出现一次，起始均值为 0。滑动时，每个差值加上同一个数，样本量和标准误保持不变。</p>
<article><label for="shift">统一增减的分数（−3 至 +3 分）</label>
<input id="shift" type="range" min="0" max="60" step="1" value="30">
<output id="stats" for="shift" aria-live="polite"></output>
<p id="ci"></p><button type="button" id="reset">回到均值为零</button></article>
<p>比较相同幅度的正负变化。方向改变时，双侧 p 值保持相同。95% 置信区间跨过零时，当前样例与平均差为零的假设相容。</p>
<p>这里用双侧配对 t 检验演示计算关系。每个位置都只代表虚拟数据，不能代替任何项目的实测结果。</p>
<script>const rows=""" + json.dumps(data['rows'], allow_nan=False) + """;
const get = id => document.getElementById(id);
function show(i) {
  const [delta,p,lo,hi] = rows[i];
  get('shift').value=i;
  get('shift').setAttribute('aria-valuetext',delta.toFixed(1)+' 分');
  get('stats').textContent='平均差 '+delta.toFixed(1)+' 分　双侧 p = '+p.toPrecision(5);
  get('ci').textContent='95% 置信区间 ['+lo.toFixed(3)+', '+hi.toFixed(3)+']';
}
get('shift').oninput=e=>show(Number(e.target.value));
get('reset').onclick=()=>show(30);
show(30);
</script></html>"""


def write_lesson(dest, *, synthetic_demo=False):
    if synthetic_demo is not True:
        raise ValueError('请先明确选择合成数据教学')
    data = lesson()
    commands = ['* Synthetic teaching data only. Fixed paired differences -4 to 4.']
    for delta in (-3, 0, 3):
        commands.append(f'display "SYNTHETIC_P {delta} " %20.14g 2*ttail(8, abs({delta})/sqrt(7.5/9))')
    dest.mkdir(exist_ok=False)
    (dest/'synthetic.html').write_text(render(data), encoding='utf8')
    (dest/'synthetic.json').write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf8')
    (dest/'synthetic.do').write_text('\n'.join(commands)+'\n', encoding='utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--synthetic-demo', action='store_true', required=True,
                        help='仅在用户主动选择合成数据教学后使用')
    parser.add_argument('output', type=Path, help='全新的独立教学目录')
    args = parser.parse_args()
    try:
        write_lesson(args.output, synthetic_demo=args.synthetic_demo)
        print('合成教学示例已生成', args.output/'synthetic.html')
    except (ValueError, OSError, ImportError, ArithmeticError) as exc:
        raise SystemExit(f'教学示例未生成。{exc}')
