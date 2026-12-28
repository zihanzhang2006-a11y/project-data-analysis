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

## 再试两个问题

- 如果没有能对应到人的编号，只剩下两次测验的平均分，能不能复原每个人的进步幅度？
- 如果你需要判断培训是否造成变化，还需要哪些对照信息？

将问题发给已安装技能的助手，要求它只拟方案。观察它是否会辨认无法配对和缺少对照这两种不同的限制。
