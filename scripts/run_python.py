"""Explicit opt-in backup for cleaned numeric data, one independent sample."""
import argparse
import csv
import json
import math
import platform
import datetime
import warnings
from itertools import permutations
from pathlib import Path
from zipfile import BadZipFile

def table(rows):
    """Validate before pandas can rename headers or infer an index."""
    import pandas as pd
    header=next(rows,None)
    if not header or any(not isinstance(key,str) or not key.strip() for key in header):
        raise ValueError('首行必须是完整的非空文本表头')
    if len({key.strip() for key in header})!=len(header):
        raise ValueError('表头重复，请核对变量名')
    def records():
        for rowno,row in enumerate(rows,2):
            if len(row)!=len(header):
                raise ValueError(f'第 {rowno} 条记录列数与表头不同')
            yield [None if cell=='' else cell for cell in row]
    # Keep text identifiers intact until numerical columns have been selected.
    return pd.DataFrame(records(),columns=header,dtype=object)

def read(path,sheet):
    import pandas as pd
    ext=path.suffix.lower()
    if sheet is not None and ext!='.xlsx':
        raise ValueError('--sheet 只适用于 XLSX')
    if ext=='.csv':
        with path.open(encoding='utf-8-sig',newline='') as stream:
            return table(csv.reader(stream,strict=True))
    if ext=='.xlsx':
        from openpyxl import load_workbook
        book=load_workbook(path,read_only=True,data_only=False)
        try:
            if sheet is None and len(book.worksheets)!=1:
                raise ValueError('多个工作表，必须用 --sheet 指定表名')
            ws=book[sheet] if sheet is not None else book.worksheets[0]
            def rows():
                for row in ws.iter_rows():
                    for cell in row:
                        if cell.data_type in ('e','f'):
                            raise ValueError(f'{ws.title}!{cell.coordinate} 有错误或公式，请核对后在副本中粘贴为值')
                    yield [cell.value for cell in row]
            frame=table(rows())
            frame.attrs['sheet']=ws.title
            return frame
        finally:
            book.close()
    if ext=='.dta':
        return pd.read_stata(path,convert_categoricals=False)
    if ext=='.sav':
        import pyreadstat
        return pyreadstat.read_sav(str(path),apply_value_formats=False,user_missing=False)[0]
    raise ValueError('支持清洗后的 CSV、XLSX、SAV、DTA')

def exact_spearman_p(y,x):
    """Count both tails by |rho|, including all index permutations with ties."""
    from scipy.stats import rankdata
    # Doubled centred midranks are integers. The denominator is permutation invariant.
    def scores(v):
        return (2*rankdata(v)-len(v)-1).astype(int).tolist()
    a,b=scores(y),scores(x)
    def score(order):
        return abs(sum(i*j for i,j in zip(a,order)))
    observed=score(b)
    return sum(score(p)>=observed for p in permutations(b))/math.factorial(len(b))

def analyze(args):
    import pandas as pd
    import numpy as np
    import scipy
    from scipy import stats
    import statsmodels
    import statsmodels.api as sm
    frame=read(args.source,args.sheet)
    cols=[args.y]+args.x
    if len(set(cols))!=len(cols) or len(cols)==0:
        raise ValueError('变量不能重复')
    if args.method=='describe' and args.x:
        raise ValueError('描述统计一次指定一个变量')
    if args.method in ('paired','pearson','spearman') and len(args.x)!=1:
        raise ValueError('该分析要求两个变量')
    if args.method=='ols' and not args.x:
        raise ValueError('回归至少需要一个自变量')
    if args.method=='paired' and not args.id:
        raise ValueError('配对分析必须用 --id 标识同一个体，宽格式每人一行')
    if args.id:
        ids=frame[args.id].astype('string').str.strip()
        if args.id in cols or ids.isna().any() or ids.eq('').any() or not ids.is_unique:
            raise ValueError('检查 ID 的重复、缺失或误入分析变量')
    for col in cols:
        v=frame[col]
        if (v.dtype.kind in "mM" or
            (v.dtype.kind=="O" and v.map(lambda t:isinstance(t,(datetime.date,datetime.time,datetime.timedelta,np.datetime64,np.timedelta64))).any())):
            raise ValueError("日期或时长列必须先按明确单位转换为数值")
    frame=frame[cols].apply(pd.to_numeric,errors='raise')
    complete=frame.dropna().astype(float)
    n=len(complete)
    if n!=args.n or n<2 or not np.isfinite(complete.to_numpy()).all():
        raise ValueError(f'有效样本 {n}，预期 {args.n}，请检查非有限值和缺失规则')
    result=dict(engine='Python',versions=dict(python=platform.python_version(),pandas=pd.__version__,
                scipy=scipy.__version__,statsmodels=statsmodels.__version__,numpy=np.__version__),
                method=args.method,columns=cols,N_input=len(frame),N=n,excluded=len(frame)-n,
                missing=frame.isna().sum().to_dict(),sheet=frame.attrs.get('sheet',args.sheet),id=args.id)
    y=complete[args.y]
    if args.method=='describe':
        result['summary']=y.describe().to_dict()
    elif args.method=='paired':
        x=complete[args.x[0]]
        diff=y-x
        tolerance=2*np.finfo(float).eps*(x.abs()+y.abs())
        if (diff-tolerance).max()<=(diff+tolerance).min() or diff.std()==0:
            raise ValueError('配对差值无变异或仅有舍入误差，不能进行 t 检验')
        test=stats.ttest_rel(y,x)
        result.update(direction='y - x',mean_difference=diff.mean(),t=test.statistic,df=n-1,
                      p=test.pvalue,CI95=list(test.confidence_interval()))
    elif args.method in ('pearson','spearman'):
        if n<3 or complete.nunique().min()<2:
            raise ValueError('样本或变异不足')
        test=(stats.pearsonr if args.method=='pearson' else stats.spearmanr)(y,complete[args.x[0]])
        result.update(correlation=test.statistic,p=test.pvalue)
        if args.method=='spearman' and n<=8:
            result.update(p=exact_spearman_p(y,complete[args.x[0]]),
                          note='双侧精确排列 p 值，按秩相关系数绝对值计数，保留并列秩')
        elif args.method=='spearman':
            result['note']='渐近 p 值，小样本或大量并列时先复核推断方法'
            if test.pvalue==0:
                warnings.warn('Spearman 渐近 p 值为数值零，引用前须复核推断方法')
    else:
        if y.nunique()<3 or 'const' in args.x:
            raise ValueError('请核查结局尺度或保留名称 const')
        design=sm.add_constant(complete[args.x],has_constant='add')
        if n<=design.shape[1] or np.linalg.matrix_rank(design)<design.shape[1]:
            raise ValueError('无残差自由度或设计矩阵非满秩')
        model=sm.OLS(y,design).fit()
        if model.ssr<=np.finfo(float).eps*model.centered_tss or (model.bse<=0).any():
            raise ValueError('近乎完美拟合或标准误异常，请复核')
        result.update(r2=model.rsquared,df_resid=model.df_resid,covariance=model.cov_type,
                      coefficients={k:dict(b=model.params[k],se=model.bse[k],p=model.pvalues[k],
                                          CI95=model.conf_int().loc[k].tolist()) for k in design.columns})
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('method',choices=['describe','paired','pearson','spearman','ols'])
    p.add_argument('--sheet')
    p.add_argument('--id')
    p.add_argument('--y',required=True)
    p.add_argument('--x',nargs='+',default=[])
    p.add_argument('--n',required=True,type=int)
    p.add_argument('--approved',action='store_true',help='仅在用户已同意 Python 或正在做合成测试时传入')
    args=p.parse_args()
    if not args.approved:
        p.error('尚未确认 Python 路径，未读取数据')
    try:
        if args.output.exists() or args.output.is_symlink():
            raise ValueError('输出已存在，请换新路径')
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter('always')
            result=analyze(args)
        notes=list(dict.fromkeys(str(w.message) for w in seen if
                  not issubclass(w.category,(DeprecationWarning,PendingDeprecationWarning,ResourceWarning))))
        result.update(warnings=notes,status='需复核' if notes else '计算完成，待核验')
        text=json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2,default=lambda x:x.item())
        with args.output.open('x',encoding='utf8') as f:
            f.write(text+'\n')
        if notes:
            raise SystemExit('存在警告，暂停引用，见 '+str(args.output))
        print('Python 已计算，待核验',args.output)
    except (ValueError,OSError,ImportError,KeyError,ArithmeticError,csv.Error,BadZipFile) as exc:
        raise SystemExit('未通过，请检查数据和依赖 '+str(exc))
