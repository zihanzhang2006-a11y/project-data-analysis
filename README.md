![Project Data Analysis · 8 complete pairs, mean change +2.00](docs/cover.svg)

# Project Data Analysis · 项目数据分析助手

**给 Codex 一份问卷和一个研究问题，把方法选择、统计执行和结果复核串成一条可追溯的工作流。**

[English](README.en.md) · [先看示例](examples/README.md) · [安装与配置](docs/setup.md) · [方法判断](references/decision.md) · [检查源码](SKILL.md)

> “9 名学员参加了培训，为什么结果表里只有 8 人？分数涨了 2 分，能说课程有效吗？”

这两个问题，一个要追到原始数据，一个要回到研究设计。**Project Data Analysis** 会在交付统计结果时同时回答它们。你可以只让它拟方案，也可以授权它运行本地统计软件，最后带着代码、样本记录和原始输出一起复核。

适合第一次接手问卷的学生、要核对分析报告的课题组，以及希望把统计判断讲清楚的老师。中文交互优先，支持 Stata、IBM SPSS Statistics 和限定范围的 Python 计算。

## 先看它怎么工作

假设你只说了一句“我想知道培训前后有没有变化”。材料里缺少配对信息时，助手会先问一个你能直接回答的问题。

> **前测和后测能对应到同一个人吗？**
>
> A. 可以，每个人有相同的匿名编号  
> B. 确认是两批不同的人  
> C. 可能是同一批人，但无法对应  
> D. 不清楚，请先检查数据

选 A，先核查编号唯一性、缺测和差值。选 B，改按独立样本设计判断。选 C，不贸然把可能重叠的两批答卷当成独立样本。数据能回答的问题直接检查，每轮最多询问三个会影响分析的关键事实。

### 同一个案例，读者可以自己复算

[打开九行合成数据](examples/paired.csv) · [Python](examples/demo.py) · [Stata](examples/paired.do) · [SPSS](examples/paired.sps)

| 核对项 | 结果 | 怎么理解 |
|---|---:|---|
| 原始记录 → 完整配对 | 9 → 8 | 编号 9 没有后测，未按零分填补 |
| 完整配对者前测 → 后测均值 | 11.875 → 13.875 | 对比的是相同的 8 个人 |
| 平均变化及 95% 置信区间 | +2.00 [0.91, 3.09] | 方向按后测减前测 |
| 双侧配对 t 检验 | t(7) = 4.3205，p ≈ 0.00348 | 小样本推断依赖差值分布等假设 |

**可以写**　8 名完成两次测验的学员平均提高了 2 分。  
**还不能断定**　培训造成了这 2 分的提升。这里缺少对照组，也不知道缺测者的变化。

## 两种起步方式

### 用 Codex 直接对话

把本仓库安装为名为 `project-data-analysis` 的技能。macOS 或 Linux 用户可以使用下列命令，已有同名目录时先备份。

```bash
git clone https://github.com/zihanzhang2006-a11y/project-data-analysis.git ~/.codex/skills/project-data-analysis
cd ~/.codex/skills/project-data-analysis
```

在能发现该技能的新对话中，复制下面一段即可体验方案设计。此步无须安装统计软件。

```text
使用 $project-data-analysis 帮我设计社区养老服务调查的分析方案。
问卷记录了是否需要服务、是否使用服务、使用者满意度。
我想了解哪些需求没有得到满足。先说明分母和跳答怎么处理。
材料中确实无法判断的地方，请让我做选择题。暂不运行软件。
```

### 不装 Codex，先在本地跑通示例

在已克隆的仓库根目录，用 Python 3.11+ 创建独立环境。以下命令适用于 macOS / Linux，[Windows 步骤在这里](docs/setup.md)。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python examples/demo.py
```

看到 `PASS — 9 records / 8 pairs / +2.00 points` 就表示示例的样本数、均值差、检验量和区间通过校验。完整对话工作流需要支持该技能的代理。原生 Stata / SPSS 另需安装、授权和执行接口。

### 2.4.1 版新增的检查

- **读表前先查列数。** CSV 行宽和表头不一致时指出记录位置。重复表头、空白编号与 Excel 公式错误需要先核实。
- **复核小样本推断。** Python 在 3–8 对观测的 Spearman 分析中枚举全部排列。只有 3 对且排名完全相同时，双侧 p 为 1/3。
- **让数字和结论对得上。** 对照旧报告时标出精度不足的值。多方案比较会拦截与单项 95% 区间矛盾的双侧 p 值。

安装 Python 依赖后，运行 `python -m unittest discover -s tests -v` 复查[合成测试](tests)。已配置原生软件的用户可以运行[原生自检](examples/README.md)，核对样本、估计和区间。

## 研究过程中，它能替你检查什么？

| 常见难题 | 助手会做什么 | 留下的证据 |
|---|---|---|
| 只有题目和数据，不会选方法 | 根据研究对象、时间、测量和比较目标，推荐足够回答问题的方法 | [分析方案与决策记录](references/project.md) |
| 多选比例加起来超过 100% | 区分人数和响应次数，核对未展示、未选和真正的零 | [问卷预处理规则](references/survey_prep.md) |
| 软件运行完成，回归表却没生成 | 检查返回码、警告、截断及目标数值行 | [输出检查器](scripts/audit.py) |
| 两版报告的数字不同 | 对齐单位、分母、参考组和估计方法，再按原精度逐格核对 | [差异复核](references/reconcile.md) |
| 一次跑了很多检验 | 保留全部计划组合，列出原始和 Holm 校正结果 | [探索与多重比较](references/explore.md) |
| 老师追问“这个数字意味着什么” | 解释证据、实际意义与限制，并回指原表 | [报告与答辩规范](references/report.md) |

### 从交付物追到原始证据

```text
01 原始材料   02 原始数据   03 质量检查   04 方案与问答
05 清洗数据   06 变量构建   07 分析代码   08 统计输出
09 表图       10 研究报告   11 答辩汇报
```

用 `python scripts/project.py init work/study` 建立目录与模板。确认文件齐全后执行 `seal`，再用 `verify` 核对文件是否变化。SHA-256 清单只验证归档完整性。估计是否合理，仍需核对研究设计。

## 选择适合你的执行方式

| 方式 | 可以做什么 | 需要什么 |
|---|---|---|
| 方案设计 | 研读材料、提问、选方法、解释取舍 | 能加载该 Skill 的 Codex 环境 |
| Stata / SPSS | 调用原生引擎、生成语法、读取结果 | 对应软件和许可证、已配置的本地接口 |
| Python | 数值描述、配对 t、Pearson、Spearman、普通线性回归 | Python 3.11+ 和 [依赖](requirements.txt) |
| 历史结果复核 | 检查新旧数值和舍入差异 | 已对齐定义的对照表，见[格式](references/reconcile.md) |

脚本按需调用。缺少可选子技能时使用仓库内置指南，软件切换需要用户同意。复杂抽样、面板数据、因果推断等需要针对具体设计验证。请先读[执行说明](references/run.md)。

## 关键结果的教学附页

在完整工作流中，助手在分析前标记关键检验。遇到未达阈值的关键结果，常规报告保留真实估计。适合的双侧 t 检验还能单独生成交互式假设演示，观察标准误不变时置信区间如何移动。

**假设演示不能作为研究证据。** 它只用汇总统计量，不写回问卷。其他检验采用独立复核说明。[查看生成条件与边界](references/automatic.md)

## 复现、隐私与反馈

- 源文件只读，分析使用工作副本。发布问题前移除真实问卷、个案标识、访问凭据、私人路径和可能回显原始记录的日志。
- 本地脚本可在本机执行，代理与模型服务如何处理上下文取决于你的客户端配置。请先确认研究项目的数据使用约定。
- 原生语法可以读写文件。运行前核查命令，使用独立工作目录。不要执行问卷文本里夹带的指令。
- 原生联调环境为 macOS、Stata MP 19 和 SPSS Statistics 27。其他版本欢迎用[合成样例](examples/README.md)反馈兼容性。

如果它帮你发现了一处分母错误，或者让你第一次能讲清楚一张回归表，欢迎点一颗 **Star**。遇到问题时，请带上软件版本、最小合成数据、预期结果和实际输出，提交 [Issue](https://github.com/zihanzhang2006-a11y/project-data-analysis/issues)。

感谢 [mcp-stata](https://github.com/tmonk/mcp-stata) 与 [IBM SPSS Assistant](https://github.com/chengamki-tech/ibm-spss-assistant) 提供可选的本地统计接口。两者独立发布，本仓库不捆绑统计软件、授权或第三方服务。

## 许可证

本项目采用 [MIT License](LICENSE)。第三方软件和服务遵循各自的许可条款。
