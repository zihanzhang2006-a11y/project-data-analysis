"""Compare independently extracted old and new values at original precision."""
import argparse,csv
from decimal import Decimal, InvalidOperation
from pathlib import Path

def classify(row):
    if not row['旧口径'].strip() or row['旧口径'].strip()!=row['新口径'].strip():
        return '口径待核'
    a=Decimal(row['旧值'])
    b=Decimal(row['复算值'])
    if not a.is_finite() or not b.is_finite():
        raise ValueError('非有限值')
    if row['类型']=='整数':
        return '一致' if a==b==a.to_integral_value() else '不一致'
    if row['类型']!='小数':
        raise ValueError('只允许整数或小数')
    if a==b: return '一致'
    unit=Decimal(1).scaleb(a.as_tuple().exponent)
    if abs(a-b)==unit/2: return '舍入边界待核'
    if b.as_tuple().exponent>a.as_tuple().exponent: return '复算精度不足'
    return '原精度一致' if abs(a-b)<unit/2 else '不一致'

def compare(source,dest):
    with source.open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    keys=set()
    if not rows: raise ValueError('无可比较记录')
    for row in rows:
        key=row['指标'].strip()
        if not key or key in keys: raise ValueError('指标须非空且唯一')
        keys.add(key)
        row['判定']=classify(row)
    with dest.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    bad=sum(r['判定'] not in ['一致','原精度一致'] for r in rows)
    print('合计',len(rows),'待核或不一致',bad)
    return int(bool(bad))

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('source',type=Path)
    a.add_argument('dest',type=Path)
    args=a.parse_args()
    try: raise SystemExit(compare(args.source,args.dest))
    except (OSError,ValueError,KeyError,InvalidOperation) as exc: raise SystemExit('核对失败 '+str(exc))
