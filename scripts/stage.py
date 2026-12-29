"""Create a verified private numeric subset for a reviewed Stata task."""
from pathlib import Path
import argparse, hashlib, json, re, os
def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def stage(src,dest,cols):
    import pyreadstat as rs
    import numpy as np
    if not dest.resolve().is_relative_to(Path.cwd().resolve()) or dest.suffix.lower()!='.dta':
        raise ValueError('目标须为当前项目内的新 .dta')
    if len(set(c.lower() for c in cols))!=len(cols) or not all(re.fullmatch('[A-Za-z_][A-Za-z_0-9]{0,31}',c) for c in cols):
        raise ValueError('列名须唯一且符合 Stata 简单名称格式')
    before=sha(src)
    try:
        d,m=rs.read_sav(str(src),usecols=cols,user_missing=True)
    except rs.ReadstatError as exc:
        raise ValueError('无法读取 SAV，请确认文件格式和完整性') from exc
    if set(d)!=set(cols) or d.empty or m.missing_ranges:
        raise ValueError('字段不完整、空表或含用户缺失定义，须先明确处理口径')
    d=d[cols]
    if not all(x.kind in 'fiu' for x in d.dtypes) or np.isinf(d.to_numpy()).any():
        raise ValueError('只支持普通数值列')
    f=open(dest,'xb',opener=lambda path,flags: os.open(path,flags,0o600))
    try:
        with f:
            d.to_stata(f,version=118,write_index=False)
        e,_=rs.read_dta(str(dest),apply_value_formats=False)
        if list(e)!=cols or not np.array_equal(d.to_numpy(),e.to_numpy(),equal_nan=True) or sha(src)!=before:
            raise ValueError('源版本、列名、值或缺失位置不一致')
    except BaseException:
        dest.unlink(missing_ok=True)
        raise
    return dict(source_sha256=before,subset_sha256=sha(dest),rows=len(d),columns=cols,checked_cells=d.size)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('target',type=Path)
    p.add_argument('columns',nargs='+')
    a=p.parse_args()
    try: print(json.dumps(stage(a.source,a.target,a.columns),ensure_ascii=False,indent=2))
    except (ValueError,OSError,ImportError) as exc: raise SystemExit(str(exc))
