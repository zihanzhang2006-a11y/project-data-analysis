# 执行路径

下列命令以技能根目录为工作目录，python 表示选定的 Python 3.11+ 解释器。将文件名换为本项目路径。原数据只读。只执行自行核读的语法，在新会话使用工作副本。日志存放在独立目录，留意原生输出可能回显数据。

## 启动检查

1. 查客户端已加载的工具，直接可调用的接口优先。需要脚本时运行 python scripts/environment.py。若使用非默认配置，给 environment.py 和 run_native.py 同时传 --config 配置路径。默认识别 CODEX_HOME，再查用户目录下 .codex/config.toml。只用可信的本地配置。
2. 按实际路径查找已配置的 Python 解释器，Windows 虚拟环境通常用 Scripts/python.exe。检查脚本只检查路径与包，不读取答卷、不启动软件。服务已列出仍须以授权可用的最小运行验证。直接 MCP 不依赖脚本环境。
3. 直连工具和脚本都不可用时，先核对软件是否有可用的本地原生运行方式。未经同意不更换指定软件。无法原生运行时按主文件的选择题处理。失败原因是模型、样本或编码时，先查数据，不得用换软件绕过问题。

## 原生工具

通过 stata_run 或 spss_connect、spss_execute_syntax 读取程序返回。使用直接工具也要保存结果正文，运行 python scripts/audit.py 日志 --expect '目标表' --expect '数值行'，另核服务状态、截断和警告。附带 run_native.py 需要 Python mcp 库和已配置的 stdio 服务，默认名为 stata 或 spss，不能单靠安装 Python 库替代原生许可。命令示例使用英文表头。

```sh
python scripts/run_native.py stata analysis.do work/stata.txt --expect 'Number of obs\s*=\s*\d+' --expect '^[ \t]*x[ \t]*\|[ \t]*[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?(?=[ \t]|$)'
python scripts/run_native.py spss analysis.sps work/spss.txt --expect '^Coefficients\s*$' --expect '^[ \t]*x[ \t]+[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?(?=[ \t]|$)'
```

按软件语言和目标指定独立证据，避免命令回显。不要将显著性或估计方向设为条件。每个核心模型单独运行。预先核查新日志路径可写。连接无返回时不建空日志。已保留错误输出时用新文件名。断连不代表命令未执行，检查文件与会话后再决定是否重跑。非零状态须核对日志和警告，禁止放松检验条件蒙混过关。SPSS 27 单独 GET 可能没有 OMS 表，可用 spss_open_data 核实人数和变量。纯保存任务验证回读结果。

下列仅作连续结局、独立记录和已完成计分的最小示例，按研究设计替换。复杂设计不可套用。

```stata
use "clean.dta", clear
summarize score x
regress score x
```

```spss
GET FILE='clean.sav'.
DESCRIPTIVES VARIABLES=score x.
REGRESSION /STATISTICS COEFF R ANOVA CI(95) /DEPENDENT score /METHOD=ENTER x.
```

## Python 备用

只有用户已选择或明确允许 Python、或合成验证时才传 --approved。无此选项脚本不读数据。该开关是操作提醒，不替代真实授权。依赖缺失时按授权在项目虚拟环境安装 python -m pip install -r requirements.txt。纯规划与原生统计执行本身无需 Python 分析包。原始双侧 t 检验复核与可选合成教学使用 SciPy，零效应演示还用 NumPy，SAV 转存用 pyreadstat、pandas 和 NumPy。缺少复核依赖时保留原生输出并说明尚未复核的项目。用户未选择合成教学时，不运行相关脚本。

```sh
python scripts/run_python.py clean.csv work/model.json ols --y score --x x --n 30 --approved
python scripts/run_python.py scores.xlsx work/pair.json paired --sheet 样本 --id pid --y post --x pre --n 8 --approved
```

输入仅接受已清洗的个体记录。CSV 为 UTF-8 逗号分隔带表头，XLSX 多表须选表。DTA 和 SAV 按原始数值读，先核标签、缺失与版本。CSV 每条记录须与表头等宽，首行不能缺名或重名。XLSX 工作表含公式或错误值时，先核对计算和单元格，再另存纯值副本。ID 去首尾空白后验空、验重，文字编号保留前导零。Excel 自定义数字格式中的前导零无法直接恢复。文本码、权重和跳答须事先处理。--n 是预先独立核出的完整个案数。describe 指定单个 --y；pearson、spearman 和 paired 各一个 x 和 y，配对差方向 y 减 x，宽表且 ID 完整唯一。ols 含截距和常规标准误，自变量须已完成有依据的编码。一次一个结果，使用本模型完整个案。记录丢失数及可能偏差。

Spearman 在 3–8 对有效观测时，假设零假设下个体可交换，对一个变量枚举所有排列，按相关系数绝对值计双侧 p，保留并列秩。8 是计算量界限。更多样本使用渐近 p，样本仍小或并列多时应另行复核。

核查 JSON 的 engine、版本、有效人数、警告、方向和区间，复算关键数值。Python 输出按项目规程做统计和报告核验，不套用英文原生表头。多类别结局、权重、组内相关、因果识别和复杂模型不在该通用脚本覆盖范围。不得偷换模型或把 Python 称作 SPSS/Stata。不能支持时给出准确限制、可核读语法或单独验证的专用实现。

## 私有工作目录与长输出

Stata 报路径超出允许范围时，先确认已授权项目目录、服务的 cwd 和工作副本位置。不要放宽服务的访问限制。转存已授权的 SAV 时，切换到私有项目根目录，新建输出子目录，用安装了 pyreadstat 与 pandas 的解释器运行下列命令。替换脚本路径和列名。

```sh
python "/path/to/project-data-analysis/scripts/stage.py" 原始.sav 工作目录/分析.dta Q2 Q3 Q4
```

只提取必要数值列，列名按源文件大小写。必须确认数据用途与访问授权，不改变原文件或放宽服务限制。保存返回的 SHA-256、行数和核对格数，失败即停。不保留标签、权重设置或缺失声明，另按原始字典核查和还原，含用户定义缺失或非数值列时改用专项处理。交付时排除个案副本。
对多模型 Stata 脚本，在完整命令或代码块之间另起一行写 * @model 。run_native.py 会分段顺序执行，维持同一会话，逐段检查、合并文本。不要跨段依赖 local 宏、未结束的循环或临时名。每个模型打印独立的结果标识和数字，并分别设置 --expect 匹配数字行。单段太长仍会暂停，先查已保存的原生日志，必要时进一步分段，禁止重放有副作用的命令。失败时留存的部分日志不得当作成功输出。
