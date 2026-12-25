# 知识产权课程论文

《数据交易中的信息边界设计与价值保护——基于 DaDaDa 跨平台数据市场的实证研究》

当前论文和实证管线统一位于 [submission](submission/README.md)。

- [完整 Markdown](submission/manuscript/paper.md)
- [逐章 Markdown 源文件](submission/manuscript/markdown/)
- [LaTeX 主文件](submission/manuscript/main.tex) · [论文 PDF](submission/manuscript/paper.pdf) · [Word](submission/manuscript/paper.docx)
- [课堂汇报](submission/presentation/)：10 分钟幻灯片与讲稿，另有 15 分钟幻灯片
- [实证 Notebook](submission/empirical/notebooks/analysis.ipynb)
- [实证结果目录](submission/empirical/results/) · [审计报告](submission/research/audit.md)
- [逐项验收](submission/research/验收.md)

## 日常使用

`make markdown` 利用当前统计结果合成 Markdown。修改逐章源文件后，运行 `make render` 生成 Markdown、LaTeX、PDF 和 Word。`make reproduce` 从固定数据重新执行分析并渲染，`make test` 核对产物。

GitHub 仓库包含固定版本的 DaDaDa submodule。克隆时使用 `git clone --recurse-submodules https://github.com/Zhanghoks/DaDaDa-IP-Research.git`，或在已有检出中执行 `git submodule update --init --recursive`。

完整环境、目录索引和复现步骤见 [submission/README.md](submission/README.md)。

## 历史材料

固定数据仍保存在 `data/source/DaDaDa/`。本地旧研究管线与文稿归档于 `archive/20261222_revision/`，上一版 Word 渲染的完整交付 ZIP 保存在 `archive/20261223_word_delivery/`。当前 Makefile 使用最新管线。

## 实证审计修订

[研究修订规格](.scratch/empirical-validity-revision/spec.md) · [审计与验收报告](submission/research/验收.md) · [第三方数据许可](submission/research/licenses/README.md)。验收入口读取固定结果摘要，CI 使用独立提交快照对比重跑结果。
