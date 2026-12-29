# 九名学员，八对数据 · Nine records, eight pairs

[返回首页](../README.md) · [English](../README.en.md) · [原始合成数据](paired.csv)

**目的**　估计参加两次测验者的平均变化，后测减前测。编号是人为生成的行标识。第九人缺少后测，不能把空白当作零。这个例子用来验证流程，不代表任何真实项目。

| 完整配对 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 前测 | 10 | 11 | 9 | 13 | 14 | 13 | 10 | 15 |
| 后测 | 13 | 12 | 11 | 13 | 16 | 16 | 11 | 19 |
| 差值 | +3 | +1 | +2 | 0 | +2 | +3 | +1 | +4 |

差值合计 16，除以 8 得 2。若用全部 9 人的前测均值与 8 人的后测均值相减，比较对象就变了。配对 t 检验还要求不同个体之间独立，样本很小时需特别关注差值分布和极端值。

## 复现 / Reproduce

从仓库根目录运行。原生统计软件请使用空白会话，将工作目录切换到仓库根目录，或把语法中的 CSV 位置改为本机绝对路径。

| 程序 | 入口 | 输出节选 |
|---|---|---|
| Python | `python examples/demo.py` | t = 4.320494，p = 0.003478 |
| Stata MP 19 | [paired.do](paired.do) | t = 4.3205，p = 0.0035 |
| SPSS Statistics 27 | [paired.sps](paired.sps) | t = 4.320，p = 0.003 |

The scripts use the same synthetic CSV. Set the working directory to the repository root or use the absolute CSV path. The difference in printed p-values is display precision. The interval is approximately [0.9054, 3.0946].

## 原生自检 / Native checks

已配置对应的本机 stdio 服务时，用装有 `mcp` 的 Python 从仓库根目录运行其中一条。每次指定一个全新的目录。脚本只复制本例的九行合成数据，分别保留语法和 `native.txt`，再从原生输出核对配对数、差值、标准差、标准误、区间、t、自由度与双侧 p。

```sh
python examples/native_demo.py stata demo-output/stata
python examples/native_demo.py spss demo-output/spss
```

支持 `--config` 指定可信的本地配置。Stata 服务需能使用示例工作目录。自动读表按英文表头与小数点设计，其他输出语言或表格布局须检查原始日志，不能只凭脚本退出状态判断统计结果。不要公开含本机路径的日志。

Use a Python interpreter with the MCP client and a configured local service for the selected engine. Each run requires a new destination. The checks expect English tables and decimal points. Review the native log if your locale or table format differs.

## 再试两个问题

- 如果没有能对应到人的编号，只剩下两次测验的平均分，能不能复原每个人的进步幅度？
- 如果你需要判断培训是否造成变化，还需要哪些对照信息？

将问题发给已安装技能的助手，要求它只拟方案。观察它是否会辨认无法配对和缺少对照这两种不同的限制。
