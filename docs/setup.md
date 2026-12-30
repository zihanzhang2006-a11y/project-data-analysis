# 安装与配置 · Setup

[中文主页](../README.md) · [English](../README.en.md) · [示例](../examples/README.md)

## 1　安装到 Codex / Install the skill

克隆后确认目录内直接包含 SKILL.md。按 [Codex 官方说明](https://developers.openai.com/codex/skills/) 使用用户级目录 `~/.agents/skills`。下载 ZIP 后手工安装也可以，解压并将目录改名为 project-data-analysis。不要把项目问卷放在技能目录内。

macOS / Linux

```bash
git clone https://github.com/zihanzhang2006-a11y/project-data-analysis.git ~/.agents/skills/project-data-analysis
cd ~/.agents/skills/project-data-analysis
```

Windows PowerShell

```powershell
git clone https://github.com/zihanzhang2006-a11y/project-data-analysis.git "$HOME\.agents\skills\project-data-analysis"
Set-Location "$HOME\.agents\skills\project-data-analysis"
```

Open a session that can discover the skill. Try the planning prompt in the [English guide](../README.en.md). For a user installation, use `$HOME/.agents/skills`. A ZIP install should place SKILL.md directly inside project-data-analysis.

### 从旧目录迁移 / Migration

已安装旧版时先备份原目录和本地修改，备份放在技能搜索目录之外。只迁移 `project-data-analysis` 这一项。若新目录已有同名文件夹，先比较内容，避免覆盖。新版本启用后，将旧版移出搜索目录，避免同时出现两个同名技能。保留原有 MCP 服务配置和 Python 环境。打开新会话，输入 `$project-data-analysis` 验证可用性。

Keep one active copy. Back up custom changes outside the skill search paths before moving the previous installation. MCP configuration and Python environments can stay in place.

## 2　可选 Python 环境 / Optional Python environment

Use Python 3.11+. Run these commands in the repository root. The demo reads only examples/paired.csv.

macOS / Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/environment.py
.venv/bin/python examples/demo.py
```

Windows PowerShell

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe scripts/environment.py
.venv\Scripts\python.exe examples/demo.py
```

后续示例中的 `python` 指本节选定的解释器。未激活环境时，macOS / Linux 请用 `.venv/bin/python`，Windows 请用 `.venv\Scripts\python.exe`。

自检只检查当前 Python 和本地服务配置。仅跑示例时，没有 mcp、Stata 和 SPSS 也可以。遇到版本冲突先检查运行脚本与安装依赖的 Python 是否来自同一环境。

## 3　原生软件 / Native execution

1. 按需安装并验证已授权的 Stata 或 IBM SPSS Statistics。先在软件里运行 [Stata 示例](../examples/paired.do) 或 [SPSS 示例](../examples/paired.sps)。
2. 按 [Stata 服务](https://github.com/tmonk/mcp-stata) 或 [SPSS 服务](https://github.com/chengamki-tech/ibm-spss-assistant) 各自的说明配置本机接口。使用客户端已提供的工具时优先直连。
3. 使用本包的 run_native.py 时，另在执行它的解释器中运行 `python -m pip install "mcp>=1.12,<2"`。配置可信 stdio 服务名 stata 或 spss。脚本接受 --config 指定其他配置路径。不要提交私人配置。
4. 新建工作目录，检查语法中的位置、文件名及输出目标。先试合成数据，再使用经授权的工作副本。读 [执行说明](../references/run.md) 了解输出检查、分段执行和失败处理。部分 SPSS 版本可能需要手动指定自带 Python 和动态库路径。

Use your own licensed software. Test the paired example in the native app first. Follow the upstream bridge instructions for your platform. The optional run_native.py client expects trusted local stdio services named stata or spss and the Python mcp package. Discovery does not verify a license. Inspect paths and commands before running syntax.

如果已经用 Git 安装，先在技能目录执行 `git status --short`。确认没有本地改动后，可用 `git pull --ff-only` 更新，并在新会话加载。手工安装则先备份旧版，使用新解压的完整目录，避免混合不同版本文件。

## 4　独立工具 / Standalone utilities

```bash
python scripts/project.py init work/study
python scripts/project.py seal work/study
python scripts/project.py verify work/study
```

Only seal after filling in the templates. Use a new project directory for a new version. The manifest checks file integrity, not analytical validity. Never commit private research records or unredacted output.
