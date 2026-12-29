"""Compare independently extracted old and new values at original precision."""
import argparse
import csv
import re
import unicodedata
from decimal import Decimal, DecimalException, localcontext
from pathlib import Path

REQUIRED = {'指标', '类型', '旧口径', '新口径', '旧值', '复算值'}
NUMBER = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?')


def classify(row):
    if not row['旧口径'].strip() or row['旧口径'].strip() != row['新口径'].strip():
        return '口径待核'
    old, new = row['旧值'].strip(), row['复算值'].strip()
    if not NUMBER.fullmatch(old) or not NUMBER.fullmatch(new):
        raise ValueError('旧值和复算值须为有限数字，范围、星号和百分号应先人工核查')
    a, b = Decimal(old), Decimal(new)
    if row['类型'] == '整数':
        return '一致' if a == b == a.to_integral_value() else '不一致'
    if row['类型'] != '小数':
        raise ValueError('只允许整数或小数')
    # The source spelling, including trailing zeros, sets the required precision.
    if b.as_tuple().exponent > a.as_tuple().exponent:
        return '复算精度不足'
    if a == b:
        return '一致'
    with localcontext() as ctx:
        ctx.prec = max(ctx.prec, len(old), len(new)) + 2
        half = Decimal(5).scaleb(a.as_tuple().exponent - 1)
        diff = abs(a - b)
        if diff == half:
            return '舍入边界待核'
        return '原精度一致' if diff < half else '不一致'


def check_cells(cells, line):
    # Reject formula-like text instead of rewriting user-provided comparison evidence.
    for value in cells:
        text = re.sub(r'^[\s\ufeff]+', '', unicodedata.normalize('NFKC', value))
        if '\x00' in value or (text.startswith(('=', '@', '+', '-')) and not NUMBER.fullmatch(text.strip())):
            raise ValueError(f'第 {line} 行含疑似公式或无效字符，请先核对原表')


def compare(source, dest):
    rows, keys = [], set()
    with source.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.reader(f, strict=True)
        header = [s.strip() for s in next(reader, [])]
        if not header or not all(header) or len(header) != len(set(header)):
            raise ValueError('表头须非空且唯一')
        check_cells(header, 1)
        if REQUIRED - set(header):
            raise ValueError('缺少必要列 ' + '、'.join(sorted(REQUIRED - set(header))))
        if '判定' in header:
            raise ValueError('判定为输出列，请使用尚未写入判定的原始对照表')
        for cells in reader:
            if not cells:
                continue
            if len(cells) != len(header):
                raise ValueError(f'第 {reader.line_num} 行列数与表头不一致')
            check_cells(cells, reader.line_num)
            row = dict(zip(header, cells))
            key = row['指标'].strip()
            if not key or key in keys:
                raise ValueError(f'第 {reader.line_num} 行指标须非空且唯一')
            keys.add(key)
            row['判定'] = classify(row)
            rows.append(row)
    if not rows:
        raise ValueError('无可比较记录')
    with dest.open('x', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=header + ['判定'])
        writer.writeheader()
        writer.writerows(rows)
    bad = sum(r['判定'] not in ['一致', '原精度一致'] for r in rows)
    print('合计', len(rows), '待核或不一致', bad)
    return int(bool(bad))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('dest', type=Path)
    args = parser.parse_args()
    try:
        raise SystemExit(compare(args.source, args.dest))
    except (OSError, ValueError, csv.Error, DecimalException) as exc:
        raise SystemExit('核对失败 ' + str(exc))
