"""Read-only discovery. Never print config contents or run a server."""
import os
import shutil
import sys
from pathlib import Path
from importlib.util import find_spec

def config_path(path=None):
    return Path(path).expanduser() if path else Path(os.getenv('CODEX_HOME') or Path.home()/'.codex')/'config.toml'

def native(name, path=None):
    import tomllib
    cfg=tomllib.loads(config_path(path).read_text(encoding='utf-8-sig')).get('mcp_servers',{}).get(name,{})
    if not cfg.get('enabled',True) or not cfg.get('command'):
        raise ValueError(f'{name} 本地服务未配置或未启用')
    if not shutil.which(cfg['command'],path=(cfg.get('env') or {}).get('PATH')):
        raise ValueError(f'{name} 服务程序不可定位，请检查命令路径')
    return cfg

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('--config',type=Path)
    a=p.parse_args()
    print('Python',sys.version.split()[0], '以下只检查当前解释器和配置，尚未验证许可或实际计算')
    if sys.version_info<(3,11):
        raise SystemExit('附带脚本请使用 Python 3.11 或更新版本')
    for name in ('stata','spss'):
        try:
            native(name,a.config)
            print(name,'已找到启动命令')
        except (OSError,ValueError,TypeError,AttributeError):
            print(name,'请检查客户端工具列表、配置和程序路径')
    for name in ('mcp','pandas','scipy','statsmodels','openpyxl','pyreadstat'):
        print(name,'可定位' if find_spec(name) else '未找到')
