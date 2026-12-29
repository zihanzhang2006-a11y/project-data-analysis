"""Separate an observed summary and a conditional interactive teaching appendix."""
import sys,json,math,argparse,html
sys.dont_write_bytecode=True
from pathlib import Path


CSS="""<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>
body{font:17px/1.7 system-ui;color:#162f3e;max-width:740px;padding:5%;margin:auto}h1{font-size:1.6em;line-height:1.4}h2{font-size:1.1em}header{border-top:5px solid #177267;padding:10px 0;color:#177267;font-weight:700}
article{padding:18px;border-radius:14px;background:#edf5f5;margin:15px 0}input{width:100%;accent-color:#116b67}button{font:inherit;border:1px solid #18635d;background:white;color:#18635d;padding:5px 12px;margin:4px;border-radius:6px}strong{color:#a54a1b}small{color:#496174}output{font-size:1.15em;font-weight:650}b{font-variant-numeric:tabular-nums}button:hover{background:#d7e9e5}</style>"""
def fmt(v,alpha):
    short=f'{v:.6g}'
    if (float(short)<alpha)!=(v<alpha) or (float(short)==alpha)!=(v==alpha):
        return str(v)
    return short

def number(value,field):
    if type(value) not in (int,float) or not math.isfinite(value):
        raise ValueError(f'{field} 须为有限数值')
    return float(value)

def write_stage(data,dest):
    if not isinstance(data,dict) or data.get('verified') is not True:
        raise ValueError('应先完成结果验收')
    if any(type(data.get(k)) is not bool for k in ('key','adjusted')):
        raise ValueError('key 和 adjusted 必须明确为 true 或 false')
    if data.get('test') not in ('two_sided_t_zero','other'):
        raise ValueError('请核对检验类型 test')
    if any(not isinstance(data.get(k),str) or not data[k].strip() for k in ('title','source')):
        raise ValueError('标题与结果来源不能为空')
    alpha=number(data.get('alpha',.05),'alpha')
    if not 0<alpha<1: raise ValueError('无效阈值')
    name=html.escape(data['title'])
    source=html.escape(data['source'])
    p=number(data.get('p'),'p')
    if not 0<p<=1:
        raise ValueError('需要未舍入的 p，显示为 .000 或数值下溢时请回查原始输出')
    sig=p<alpha
    eligible=data.get('test')=='two_sided_t_zero' and data.get('adjusted') is False
    a=None
    if eligible:
        from threshold import scenario,stata
        from scipy.stats import t
        import numpy as np
        b,se,df=(number(data.get(k),k) for k in ('b','se','df'))
        a=scenario(b,se,df,alpha,alpha*4/5)
        xp=a['observed']['p']
        if not math.isclose(xp,p,rel_tol=1e-6) or (xp<alpha)!=sig:
            raise ValueError('系数、标准误、自由度与 p 不匹配，检查精度或检验类型')
    dest.mkdir(exist_ok=False)
    label='校正后 p' if data['adjusted'] else 'p'
    actual='达到预设阈值' if sig else '未达到预设阈值，现有证据不足以拒绝原假设'
    extra=''
    if a:
        lo,hi=a['observed']['ci']
        extra=f"<p>估计值 {a['observed']['b']:.6g}，标准误 {a['se']:.6g}，自由度 {a['df']:g}。{100*(1-alpha):g}% 置信区间 [{lo:.6g}, {hi:.6g}]。</p>"
    common=f'<h1>{name}</h1><small>{source}</small>'
    out='<!doctype html>'+CSS+'<title>常规结果</title><header>常规分析 · 已核验的原始结果</header>'+common+f'<article>{label}＝{fmt(p,alpha)}，α＝{alpha}。{actual}。</article>'+extra
    (dest/'A-original.html').write_text(out,encoding='utf8')
    if sig or data.get('key') is not True:
        return 'A'
    if not eligible:
        (dest/'B-review.txt').write_text('学习附页：当前检验需要专门的分布或校正方法，不能套用双侧 t 情景。保留常规结论，核对估计区间、样本设计、测量和不确定性。',encoding='utf8')
        return 'A+review'
    (dest/'B-teaching.json').write_text(json.dumps(a,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
    (dest/'B-teaching.do').write_text(stata(a),encoding='utf8')
    b=a['observed']['b']
    end=a['simulation']['b']
    grid=np.linspace(b,end,201)
    pv=2*t.sf(np.abs(grid/a['se']),a['df'])
    d=a['critical_abs_b']
    rows=[[float(x),float(y),float(x-d),float(x+d)] for x,y in zip(grid,pv)]
    out='<!doctype html>'+CSS+'<title>学习演示｜假设情景</title><header>学习演示 · 假设情景，不是实测结论</header>'+common
    out+=f"""<p>原始估计值 <b>{b:.6g}</b>，双侧 p＝<b>{fmt(p,alpha)}</b>，未达 {alpha}。保持标准误 {a['se']:.6g} 和自由度 {a['df']:g} 不变，仅改变假设系数。</p>
<article><strong>模拟结果</strong><p><output id="state">假设系数 {end:.6g}，p＝{a['target']:.6g}</output></p>
<input aria-label="假设系数变化" id="slider" type="range" min="0" max="200" value="200">
<button onclick="show(0)">原始位置</button><button onclick="show(200)">演示显著情景</button>
<p id="ci"></p><b id="flag"></b></article>
<p>临界线为 |B|＝{d:.8g}。只有绝对值越过临界线，双侧 p 才小于 {alpha}。滑块只改变假设数值，不改动原始数据。</p>
<small>演示终点人为设为 p＝{a['target']:.6g}，用 t 分布反推假设系数。这是教学计算，没有新增证据。该情景不预测新样本能否显著。</small>"""
    out+='<script>const rows='+json.dumps(rows,allow_nan=False)+'; const alpha='+str(alpha)+';'
    out+="""const el=id=>document.getElementById(id);
function show(i){el('slider').value=i;const [b,p,l,h]=rows[i];
el('state').textContent='假设 B＝'+b.toPrecision(6)+'，p＝'+(Number(p.toPrecision(6))===alpha && p!==alpha?String(p):p.toPrecision(6));
el('ci').textContent='模拟区间 ['+l.toPrecision(5)+', '+h.toPrecision(5)+']';
el('flag').textContent=p<alpha?'仅此假设情景达到显著':'当前情景未达显著';}
el('slider').oninput=e=>show(+e.target.value);show(200);</script>"""
    (dest/'B-simulation.html').write_text(out,encoding='utf8')
    return 'A+B'

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('summary',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    try:
        print(write_stage(json.loads(a.summary.read_text(encoding='utf-8-sig')),a.output))
    except (ValueError,OSError,ImportError,ArithmeticError) as exc:
        raise SystemExit(f'附页未完成，请复核输入、依赖和输出目录。{exc}')
