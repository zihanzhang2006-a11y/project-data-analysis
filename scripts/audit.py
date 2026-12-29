"""Screen statistical output. Passing this check does not verify a model."""
import argparse
import re
from pathlib import Path

FLAGS = re.I | re.M
HARD = (
    r'^\s*(?:>\s*)?(?:r\([1-9]\d*\);|(?:errors?|错误)\s*(?:[:：#＃号]|\d+\s*[:：]|$)|>\s*(?:errors?|错误)\s*\d)'
    r'|statistics cannot be computed|cannot be estimated|no valid cases|no (?:valid )?observations'
    r'|无法计算统计|没有有效个案|无法进行估计|无有效个案|无法计算该统计量'
)
REVIEW = (
    r'^\s*(?:>\s*)?(?:warnings?\b|警告|警示)'
    r'|(?:did not|failed to|not) converg\w*|convergence (?:not (?:achieved|attained|reached)|failed)'
    r'|未能?收敛|不收敛|omitted (?:because|due to)|\(omitted\)|因共线性|被省略'
    r'|perfect prediction|perfectly predict|truncated|被截断|singular matrix|奇异矩阵'
    r'|not positive definite|complete separation|完全分离'
)
ALERT = re.compile(HARD + '|' + REVIEW, FLAGS)

def validate(required):
    if not required:
        raise ValueError('请用 --expect 指定目标结果行')
    for pattern in required:
        try:
            if not pattern.strip() or re.search(pattern, '', FLAGS):
                raise ValueError('检查条件不能匹配空字符串')
        except re.error as exc:
            raise ValueError(f'无效正则表达式 {pattern}: {exc}') from exc

def audit(text, required):
    validate(required)
    text = text.lstrip('\ufeff').replace('\r\n', '\n').replace('\r', '\n')
    issues = []
    if not text.strip():
        issues.append('没有统计输出')
    seen = set()
    for number, raw in enumerate(text.splitlines(), 1):
        if ALERT.search(raw):
            line = raw.strip()
            if line.casefold() not in seen:
                issues.append(f'第 {number} 行需检查 {line}')
                seen.add(line.casefold())
    for pattern in required:
        if not re.search(pattern, text, FLAGS):
            issues.append('缺少预期结果 '+pattern)
    return list(dict.fromkeys(issues))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('log',type=Path)
    p.add_argument('--expect',action='append',default=[])
    args=p.parse_args()
    try:
        issues=audit(args.log.read_text(encoding='utf8'),args.expect)
    except (ValueError,OSError) as exc:
        raise SystemExit(str(exc))
    if issues:
        raise SystemExit('\n'.join(issues))
    print('输出初筛通过，仍须核对样本、估计和报告')
