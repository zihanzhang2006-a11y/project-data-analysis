"""Educational two-sided t sensitivity, summary inputs only."""
import argparse, math, json
from pathlib import Path
from scipy.stats import t

def scenario(b,se,df,alpha=.05,target=.04):
    if not all(math.isfinite(v) for v in [b,se,df,alpha,target]) or se<=0 or df<=0 or not 0<target<alpha<1:
        raise ValueError('需要有限系数、正标准误和自由度，并满足 0 < 演示目标 < 阈值 < 1')
    crit=t.isf(alpha/2,df)
    sign=-1 if b<0 else 1
    bound=crit*se
    def row(coef):
        return dict(b=coef,t=coef/se,p=2*t.sf(abs(coef/se),df),ci=[coef-bound,coef+bound])
    base=row(b)
    simulated=sign*se*t.isf(target/2,df) if base['p']>=alpha else b
    demo=row(simulated)
    numbers=[bound,simulated,simulated-b,base['t'],demo['t'],*base['ci'],*demo['ci']]
    if (not all(map(math.isfinite,numbers)) or not 0<base['p']<=1
            or not 0<demo['p']<alpha or bound<=0):
        raise ValueError('数值范围不可靠，请检查输入')
    return dict(label='教学情景，非新增观测或真实回归',df=df,se=se,alpha=alpha,target=target,
                observed=base,critical_abs_b=bound,gap=max(0,bound-abs(b)),
                assumed_change=simulated-b,simulation=demo)

def stata(s):
    return f"""* Teaching scenario only. No individual records are used.
scalar df_lab={s['df']}
scalar se_lab={s['se']}
scalar b_lab={s['observed']['b']}
scalar alpha_lab={s['alpha']}
scalar target_lab={s['target']}
scalar orig_lab=2*ttail(df_lab,abs(b_lab/se_lab))
scalar limit_lab=se_lab*invttail(df_lab,alpha_lab/2)
scalar sim_lab=cond(orig_lab<alpha_lab,b_lab,cond(b_lab<0,-1,1)*se_lab*invttail(df_lab,target_lab/2))
display "OBSERVED_P " %20.14g orig_lab
display "CRITICAL_ABS_B " %20.14g limit_lab
display "SIMULATION_ONLY_B " %20.14g sim_lab
display "SIMULATION_ONLY_P " %20.14g 2*ttail(df_lab,abs(sim_lab/se_lab))
"""
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('b','se','df'):
        p.add_argument('--'+k,type=float,required=True)
    p.add_argument('--alpha',type=float,default=.05)
    p.add_argument('--target',type=float,default=.04)
    p.add_argument('out',type=Path)
    a=p.parse_args()
    s=scenario(a.b,a.se,a.df,a.alpha,a.target)
    a.out.mkdir(exist_ok=False)
    (a.out/'teaching.json').write_text(json.dumps(s,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
    (a.out/'teaching.do').write_text(stata(s),encoding='utf8')
    print('原始 p',s['observed']['p'],'教学假设 p',s['simulation']['p'])
