# 附录 H　研究代码与复现说明

使用 Python 3.12，依赖版本见 empirical/requirements.txt。将官方仓库置于相对路径 ../data/source/DaDaDa，并检出第四章所列提交。在 submission 目录执行 python run.py，顺序核验输入、构建样本、估计模型、生成附表、图和论文，并保存已执行的 empirical/notebooks/analysis.ipynb。随机数种子为 42。重抽以挂牌为单位，不模拟供应商层面的联合变化。复现环境与独立执行方式见 README.md。

正文、摘要和附表由同一批 empirical/results 文件生成。电子附表中的缺失表示无法观察或相应统计量不适用。图形同时保存为 PDF、SVG 与 PNG。计价量纲不同的两项价格研究互不合并。正文所称价格均为商品目录所示金额。

## H.1　从结论定位到原始记录

以试用版的历史窗口为例，在 pairs.csv 中依 fid 找到免费页，用 pid 找到商业页。用这两个标识查询 evidence.csv 中的 code 与 context，可分别看到时间和匿名处理用语。再把标识中的数字部分作为原始表内的记录序号，核对原始描述，避免把规范化造成的标点或空白变化理解为内容差异。对一项没有命中的声明，也应回读原文检验词典可能遗漏的表达。

核对明细报价时，应先用 api_screen.csv 检查计价原文和入样原因，再在 api.csv 查看任务、价格和 flags。support.csv 显示该交易所和任务下是否有另一种输出可以直接比较。若另一组不存在，即使产品进入整体回归，也无法在该单元内构造直接价差。leverage.csv 和 loo.csv 分别显示模型对特征组合的敏感程度以及移除单条记录后的明细系数，两者可用记录号对照。

## H.2　估计结果的阅读顺序

主结果按 model 和 term 联合检索。H1share 对应 share，H2 对应 same，H3 对应 trial，H4 对应 RawRecord。系数文件的 lo 和 hi 是按相应方差方法计算的双侧区间。对价格比和计数比，应同时对点估计和两个端点取指数。样本比例与描述性均值按原始观测计算，回归中的族权重不回填到分布表。结果清单及摘要值可分别由 empirical/results.sha256 和 empirical/results/values.json 核查。
