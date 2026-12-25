# 数据交易中的信息边界设计与价值保护

优先阅读 [Markdown 全文](manuscript/paper.md)、[LaTeX PDF](manuscript/paper.pdf) 和 [实证 Notebook](empirical/notebooks/analysis.ipynb)。可编辑 Word 见 [paper.docx](manuscript/paper.docx)。

## 目录

| 路径 | 内容 |
|---|---|
| manuscript/markdown/ | 题名摘要、八章正文、参考文献、A—H 附录，逐章 Markdown 源文件 |
| manuscript/paper.md | 从源文件及统计结果合成的完整论文 |
| manuscript/main.tex | 从完整 Markdown 转换的可独立编译 LaTeX 源码 |
| manuscript/layout.tex | LaTeX 版式模板 |
| manuscript/paper.pdf、paper.docx | XeLaTeX 渲染论文与可编辑 Word |
| empirical/scripts/ | 数据审计、版本配对、API 分类、模型、图表、合稿、渲染与验证 |
| empirical/notebooks/analysis.ipynb | 已执行 Notebook，分析代码随格内嵌入 |
| empirical/results/audit/ | 原始数据摘要、行去向、价格五态审计、接口筛选、声明与反例证据 |
| empirical/results/samples/ | 版本候选、A级配对、国际有效挂牌、API 样本及交互模型样本 |
| empirical/results/tables/ | 平台矩阵、维度共现、描述统计、分类频数、API 价格、近似配对与边际差异 |
| empirical/results/models/ | 全部回归系数、标准误、区间及重抽参数 |
| empirical/results/diagnostics/ | Poisson 数值诊断、共同支持、高杠杆与逐项删除结果 |
| empirical/figures/ | 同源绘图的 PDF 矢量、SVG、PNG 三种格式 |
| empirical/design.md、design.sha256 | 分析规格说明与关键脚本摘要 |
| empirical/results.sha256 | 28 份正式 CSV 的摘要清单 |
| research/ | [审计报告](research/audit.md)、文献核验元数据、[验收报告](research/验收.md) |
| presentation/ | 课堂汇报：10 分钟幻灯片与讲稿，15 分钟幻灯片 |

## 修改论文

编辑 manuscript/markdown 下编号的 Markdown 章节（参考文献内容在 references.md）。其中双花括号变量由 compose.py 从唯一正式统计结果填入，公式使用 Markdown 内的 LaTeX 数学表达式。paper.md、main.tex、paper.pdf 和 paper.docx 均可重新生成。

在项目根目录运行：

```sh
make markdown   # 合成全文，适于先检查 Markdown
make render     # 使用现有 CSV 合稿，编译 XeLaTeX，并导出 Word
make reproduce  # 重算全部实证结果、Notebook、图表及论文
make test       # 核验样本、统计数字、引用与文档
```

GitHub 检出可使用 `git submodule update --init --recursive` 获取固定版本的数据仓库。独立 ZIP 解压时仅包含 submission，可按下列命令准备数据仓库（已有固定检出可直接使用）。

```sh
git clone https://github.com/ZJU-DIVER/DaDaDa.git data/source/DaDaDa
git -C data/source/DaDaDa checkout --detach ead4f7f88f22933fcdc3a8bf2f239294a6cb6c3c
cd submission
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r empirical/requirements.txt
cp empirical/results.sha256 /tmp/dadada-before.sha256
python run.py
shasum -a 256 -c /tmp/dadada-before.sha256
```

本地原工作区已有上级 .venv，可直接用 ../.venv/bin/python run.py。python run.py --analysis-only 只重算 Notebook、数据、图表及 Markdown。python run.py --render-only 使用当前统计输出编译论文。PDF 需要 TeX Live/MacTeX（XeLaTeX、ctex、latexmk）及中文字体，Word 方程转换需要 Pandoc。macOS 使用宋体及苹方，Linux 可安装 Noto Serif CJK SC 和 Noto Sans CJK SC。也可进入 manuscript 直接运行 latexmk -xelatex main.tex。图形引用 empirical/figures 中的矢量 PDF。

Notebook 可在 empirical/notebooks 直接打开并依次执行。REBUILD=False 时读取现存结果。源脚本通过路径模块定位数据和输出。Notebook 由 notebook.py 从实际脚本生成，避免维护两份不同的分析代码。

## 实证边界

唯一数据输入为固定版本的 raw_data 与 preprocess_data 各九份 CSV。prepare.py 对工作区文件与 git show 逐字节比对，以原始行号恢复记录来源。H1/H3 按商业 id 去重。H2 以版本对为单位，同一族权重合计一。H4 在任务与市场内作加性调整，overlap 规格仅比较同交易所同任务内的两组。coefficients.csv 含全部规格公式、方差估计与拟合度，Poisson 的 platformP 和 noMask 仅为数值诊断。

没有独立双人标注，不能估计人工配对准确率、召回率及一致性。API 任务筛选采用固定记录清单和原文证据，严格同源且同授权的配对为零，near.csv 仅展示近似案例。附录 B 的个人贡献归属依委托暂缓。文献元数据保存在 research/crossref.json。分析不调用外部数据服务。

## 实证有效性修订（基线 354402e）

本轮全量审计覆盖 290 项北京、浙江正价按次候选。任务、输出、排除原因及原始文本定位保存在 empirical/api_adjudication.csv，价格在任务及输出判定之后关联。辅助审读不是独立人工双标。empirical/pair_assisted_review.csv 记录固定种子抽取样本及低文本相似 A 级候选的辅助核查；正式候选和独立复核材料分别见 candidates.csv 和 pair_qc.csv。trial_state 区分规则确认、待定、未观察与免费挂牌，主模型排除待定；rights.csv 按用途保留明确许可的极性及未知状态。价格主样本核验单一收费及原价重算。历史版本的结果与判断保留于 Git 基线。

`make test` 默认读取正式摘要清单并检查当前产物，不会更新期望值。新一轮有效分析变更后，在核查新结果及论文的前提下，可明确使用 `python run.py --refresh-baseline` 生成新的已验收摘要。CI 运行时先校验已检出的摘要，独立保存提交中的结果，随后重算并比较分类值和稳定数值（相对误差 1e-6、绝对误差 1e-8）。对已明确分离的计数诊断仅检查规格、样本及病态条件，避免赋予其数值推断意义。公开数据来源与适用第三方许可见 [research/licenses](research/licenses/README.md)。

中位数 Bootstrap 采用绝对损失线性规划，多个系数解可能取得相同目标值。跨平台验收按相同种子和满秩抽样逐次计算绝对损失，并严格比较正文的 RawRecord 百分位区间；等价参数向量差异单独记录，原始重抽向量均保留。任何损失或报告区间不一致均报错。
