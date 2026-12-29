"""Create, seal or verify a local project. No raw data copied."""
import argparse, hashlib, json, re
from pathlib import Path
folders = "01_原始材料 02_原始数据 03_质量检查 04_方案与问答 05_清洗数据 06_变量构建 07_分析代码 08_统计输出 09_表图 10_研究报告 11_答辩汇报".split()
def fingerprint(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('清单含有重复字段')
    return result

def read_manifest(index):
    try:
        manifest = json.loads(index.read_text(encoding='utf-8-sig'), object_pairs_hook=unique_fields)
        hashes = manifest['sha256']
        if not isinstance(hashes, dict):
            raise ValueError
        for name, digest in hashes.items():
            if not name or not isinstance(digest, str) or not re.fullmatch('[a-f0-9]{64}', digest):
                raise ValueError
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError('清单格式损坏，无法验证，请找回原清单') from exc
    return hashes

def snapshot(root):
    files={}
    for p in sorted(root.rglob('*')):
        if p.is_symlink():
            raise ValueError(f"请移除外部链接后归档 {p}")
        if p.is_file() and p != root/'manifest.json':
            files[p.relative_to(root).as_posix()] = fingerprint(p)
    return files
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('action',choices=['init','seal','verify'])
    a.add_argument('root',type=Path)
    cmd=a.parse_args()
    root=cmd.root
    index=root/'manifest.json'
    if root.is_symlink() or index.is_symlink():
        raise SystemExit('项目目录和清单不能是链接')
    if cmd.action=='init':
        if root.exists(): raise SystemExit('项目已存在，请使用新目录')
        root.mkdir(parents=True,exist_ok=False)
        for d in folders: (root/d).mkdir()
        (root/folders[3]/'决策记录.md').write_text('# 项目决策记录\n\n|轮次|依据与问题|选项与回答|分析变化|尚未确认|\n|---|---|---|---|---|\n',encoding='utf8')
        (root/folders[5]/'变量表.md').write_text('# 变量构建\n\n|题号与原义|选项与原码|适用对象|新变量与公式|方向与参考组|缺失规则|依据与核验|\n|---|---|---|---|---|---|---|\n',encoding='utf8')
        for i,name,text in [
            (3,'分析方案.md','# 分析方案与开工说明\n\n核心问题：\n\n样本、分母与排除：\n\n路径、方法和原因：\n\n软件与版本：\n\n交付文件：\n\n## 分析开始前登记\n主结果与估计量、变量角色、替代条件、缺失规则、敏感性检查、探索范围、修订原因。'),
            (9,'研究报告.md','# 研究报告\n\n## 研究问题与样本流程\n\n## 方法与软件\n\n## 结果\n\n表 1　标题（写明分母和单位）\n\n|指标|估计值|95%区间|p 值|\n|---|---|---|---|\n\n表注及原始输出位置：\n\n一句话结论：\n\n数据证据：\n\n实际意义：\n\n不能说明什么：\n\n## 局限与复现路径'),
            (10,'导师问答.md','# 汇报与答辩\n\n## 一分钟汇报\n\n## 为什么用这个方法？\n\n## 变量如何计分？谁没有进入分析？\n\n## 核心数字代表什么？\n\n## 有哪些其他解释和限制？\n\n## 如何复现或改进？')]:
            (root/folders[i]/name).write_text(text+'\n',encoding='utf8')
    else:
        if cmd.action=='verify' and not index.is_file():
            raise SystemExit('未找到 manifest.json。请确认项目路径或找回原清单，不能用新清单证明旧文件完整。')
        if cmd.action=='seal' and index.exists():
            raise SystemExit('已有清单，拒绝覆盖。请用 verify 或建立新版本。')
        if not all((root/d).is_dir() for d in folders): raise SystemExit('目录不完整')
        try:
            if cmd.action=='verify':
                old=read_manifest(index)
            files=snapshot(root)
        except (ValueError, OSError) as exc:
            raise SystemExit(str(exc))
        if cmd.action=='seal':
            with index.open('x',encoding='utf8') as f:
                json.dump(dict(skill='2.4.1',sha256=files),f,ensure_ascii=False,indent=2)
        else:
            changed=old.keys() ^ files.keys()
            changed.update(k for k in old.keys() & files.keys() if old[k]!=files[k])
            if changed: raise SystemExit('新增、变更或缺失 '+str(sorted(changed)))
            print('Verified',len(files),'files')
