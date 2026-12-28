"""Learning mode. Compare every estimate in a fixed family, keeping failed checks visible."""
import argparse,csv,json,math,re
from pathlib import Path

def holm(ps):
    if not ps or not all(0<=v<=1 for v in ps):
        raise ValueError('p 值必须在 0 到 1 之间')
    out=[1.0]*len(ps)
    top=0
    for rank,i in enumerate(sorted(range(len(ps)),key=ps.__getitem__)):
        top=max(top,min(1.,(len(ps)-rank)*ps[i]))
        out[i]=top
    return out

def collect(plan,log):
    keys=[p['key'] for p in plan]
    if not keys or len(keys)!=len(set(keys)) or not all(re.fullmatch('[A-Za-z][A-Za-z0-9_]*',k) for k in keys):
        raise ValueError('计划编号缺失、重复或无效')
    if len(set((p['outcome'],p['group']) for p in plan))!=len(keys):
        raise ValueError('指标与人群组合重复，须明确区分口径')
    rows={}
    for line in log.splitlines():
        if not line.startswith('EXPLORE '):continue
        _,key,n,b,se,lo,hi,p=line.split()
        if key in rows:raise ValueError('重复输出 '+key)
        values=[float(v) for v in (b,se,lo,hi,p)]
        if int(n)<2 or not all(map(math.isfinite,values)) or not values[2]<=values[0]<=values[3] or values[1]<=0:
            raise ValueError('估计值或区间异常 '+key)
        rows[key]=[int(n),*values]
    if set(rows)!=set(keys):
        raise ValueError('输出与计划不符，停止汇总 '+str(sorted(set(rows)^set(keys))))
    adj=holm([rows[k][-1] for k in keys])
    table=[]
    for spec,q in zip(plan,adj):
        k=spec['key']
        n,b,se,lo,hi,p=rows[k]
        flag='校正后仍低于0.05' if q<.05 else '仅原始p低于0.05' if p<.05 else '未低于0.05'
        table.append([k,spec['outcome'],spec['group'],n,b,se,lo,hi,p,q,flag])
    return table

def export(path,header,rows):
    with path.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(header)
        w.writerows(rows)

def demo(dest):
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
    export(dest,['模拟轮次','完整样本p','逐一排除后的最小p','逐一排除后的最大p','从不显著变为显著'],
           ((i+1,base[i],low[i],loo[i].max(),int(base[i]>=.05 and low[i]<.05)) for i in range(len(x))))
    print('5000 次零效应模拟，全样本低于阈值、任一排除后低于阈值、新增跨线的次数',
          int((base<.05).sum()),int((low<.05).sum()),int(((base>=.05)&(low<.05)).sum()))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    modes=parser.add_subparsers(dest='mode',required=True)
    for name,args in [('compare',['plan','log','output']),('demo',['output'])]:
        sub=modes.add_parser(name)
        for a in args:sub.add_argument(a,type=Path)
    a=parser.parse_args()
    if a.mode=='demo':demo(a.output)
    else:
        import sys
        sys.dont_write_bytecode=True
        from audit import audit
        log=a.log.read_text(encoding='utf8')
        alerts=audit(log,['^EXPLORE '])
        if alerts:raise SystemExit('\n'.join(alerts))
        rows=collect(json.loads(a.plan.read_text(encoding='utf8')),log)
        export(a.output,['编号','因变量','人群','有效N','系数','标准误','单项95%下限','单项95%上限','原始p','Holm校正p','事后探索状态'],rows)
        print('总数、原始低于0.05、校正后低于0.05',len(rows),sum(r[8]<.05 for r in rows),sum(r[9]<.05 for r in rows))
