"""Run the synthetic paired example on one licensed native engine via stdio MCP."""
import argparse
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
NUMBER = r'([-+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][-+]?[0-9]+)?)'
HEADERS = {'stata': r'^Paired t test\s*$', 'spss': r'^Paired Samples Test\s*$'}
ROWS = {'stata': r'^[ \t]*diff[ \t]*\|[ \t]+',
        'spss': r'^[ \t]*Pair 1[ \t]+post - pre[ \t]+'}


def check(text, engine):
    """Validate the bundled example against independent expected numbers."""
    def numbers(pattern):
        matches = list(re.finditer(pattern, text, re.M))
        if len(matches) != 1:
            raise ValueError('预期唯一的英文结果行，请检查表头、地区格式和日志完整性')
        return tuple(map(float, matches[0].groups()))

    if engine == 'stata':
        n, diff, se, sd, lo, hi = numbers(ROWS[engine] + r'[ \t]+'.join([NUMBER]*6) + r'[ \t]*$')
        t, = numbers(r'mean\(diff\) = mean\(post - pre\)\s+t\s*=\s*' + NUMBER)
        df, = numbers(r'Degrees of freedom\s*=\s*' + NUMBER)
        p, = numbers(r'Pr\(\|T\| > \|t\|\)\s*=\s*' + NUMBER)
        tol = .000051
    else:
        n, = numbers(r'^\s*Pair 1[ \t]+post[ \t]+[-.0-9]+[ \t]+([0-9]+)\b')
        diff, sd, se, lo, hi, t, df, p = numbers(ROWS[engine] + r'[ \t]+'.join([NUMBER]*8) + r'[ \t]*$')
        tol = .000501
    values = (n, diff, sd, se, lo, hi, t, df, p)
    expected = (8, 2, 1.30930734, .46291005, .90539167, 3.09460833, 4.3204938, 7, .0034780843)
    for label, actual, target in zip('N diff SD SE lower upper t df p'.split(), values, expected):
        if not math.isclose(actual, target, rel_tol=0, abs_tol=tol):
            raise ValueError(f'{engine} 示例 {label} 数值不符，得到 {actual}，请核对输出')
    return f'PASS {engine} | N={n:g}, post-pre={diff:+.2f}, CI=[{lo:g}, {hi:g}], t({df:g})={t:g}, p={p:g}'


def run(engine, out, config):
    out = out.resolve()
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    data = out / 'examples' / 'paired.csv'
    data.parent.mkdir()
    shutil.copyfile(ROOT/'examples'/'paired.csv', data)
    ext = 'do' if engine == 'stata' else 'sps'
    syntax = out / f'paired.{ext}'
    code = (ROOT/'examples'/syntax.name).read_text(encoding='utf8')
    if engine == 'spss':
        if any(c in str(data) for c in '\r\n'):
            raise ValueError('目录名不能含换行')
        code = code.replace('examples/paired.csv', str(data).replace("'", "''"))
    syntax.write_text(code, encoding='utf8')
    log = out / 'native.txt'
    cmd = [sys.executable, ROOT/'scripts/run_native.py', engine, syntax, log,
           '--expect', HEADERS[engine], '--expect', ROWS[engine] + NUMBER]
    if config:
        cmd += ['--config', config.absolute()]
    subprocess.run(cmd, cwd=out, check=True)
    print(check(log.read_text(encoding='utf8'), engine))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('engine', choices=['stata', 'spss'])
    parser.add_argument('new_directory', type=Path)
    parser.add_argument('--config', type=Path)
    args = parser.parse_args()
    try:
        run(args.engine, args.new_directory, args.config)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f'示例未通过，请检查路径、软件及原始输出。{exc}')
