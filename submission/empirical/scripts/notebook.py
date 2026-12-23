import nbformat as nb,os,sys,json,tempfile
from nbclient import NotebookClient
from pathlib import Path
from paths import SCRIPTS, NOTEBOOKS, SUBMISSION
md=nb.v4.new_markdown_cell;code=nb.v4.new_code_cell
cells=[md('# DaDaDa｜信息边界与价值保护\n从固定提交重建论文的分析文件。在本 Notebook 所在目录或 submission 中依次执行。默认重算全部样本与估计，若只想查阅已保存结果，将 REBUILD 设为 False。下列脚本正文内嵌，分步在独立命名空间运行。'),code("""from pathlib import Path
from IPython.display import display, Image, Markdown
import pandas as pd, json, sys
submission = next(p for p in (Path.cwd(), *Path.cwd().parents)
                  if (p/'empirical/scripts/paths.py').is_file())
sys.path.insert(0, str(submission/'empirical/scripts'))
from paths import EMPIRICAL, MANUSCRIPT, FIGURES, RESULTS, result_file
REBUILD=True
def read(name): return pd.read_csv(result_file(name))
def stage(src):
    if REBUILD: exec(compile(src,'analysis-stage','exec'),{})
assert (EMPIRICAL/'design.md').exists()
display(Markdown((EMPIRICAL/'design.md').read_text()))""")]
for filename,title,note,display in [
('prepare','01　原始文件、收费审计与版本构造','核验提交和每个文件的字节，按原始行号保留去向。规则确认进入配对估计；待定从主价格/概率规格分离。描述编码和八类许可分别保存来源定位。',"""display(pd.crosstab(read('audit').market,read('audit').status),read('international').trial_state.value_counts(),pd.crosstab(read('pairs').fmarket,read('pairs').pmarket),read('pairs').groupby('same')[['fcount6','pcount6','fexplicit','exclusive6']].mean(),read('rights').drop_duplicates(['id','right']).groupby(['right','state']).size().unstack(fill_value=0))"""),
('api','02　风控接口样本','记录号从一开始。先识别类型与计费单位；逐项复核表与原始文本摘要绑定，输出编码基于目录承诺。',"""display(pd.crosstab(read('api_screen').market,read('api_screen')['filter']),pd.crosstab(read('api').task,read('api').G))"""),
('model','03　估计、聚类方差与共同支持','H1 至 H4 分别针对商业挂牌、配对、美元正价及人民币按次样本。重点检查不稳定的 Poisson 规格，不据此作推断。',"""d=read('coefficients')
display(d[d.term.isin(['trial','share','RawRecord','same:dist','same:alt','same'])],read('poisson'),read('margins'))"""),
('supplement','04　重抽与反例','中位数重抽按绝对损失求解。近似案例不计入严格配对。',"""display(read('bootstrap').RawRecord.quantile([.025,.975]),read('bootstrap_median').RawRecord.quantile([.025,.975]),read('near'),read('descriptives'),read('mismatch'))"""),
('figures','05　正文图形','图片直接读取边际差异与接口样本。',"""for n in ['margins','prices']: display(Image(filename=str(FIGURES/(n+'.png')),width=680))"""),
('compose','06　摘要、统计表及文稿','使用同一批 CSV 计算正文数值。正文保留统计不确定性与识别限制。',"""display(Markdown((MANUSCRIPT/'paper.md').read_text().split('# 一、')[0]))
display(pd.Series(json.loads((RESULTS/'values.json').read_text())))""")]:
 src=(SCRIPTS/(filename+'.py')).read_text()
 cells.extend([md('## '+title+'\n'+note),code("stage(r'''\n"+src+"\n''')\n"+display)])
cells+=[md('## 07　交叉核对'),code("""q=read('pairs'); a=read('api'); x=read('international')
assert q.groupby('family').weight.sum().round(10).eq(1).all()
assert set(x.loc[x.trial==1,'id'])==set(q.pid)
assert (a.Price>0).all() and a.G.notna().all()
assert len(a)==d.loc[d.model=='H4','N'].iloc[0]
assert len(q)==d.loc[d.model=='H2','N'].iloc[0]
assert not read('near').strict.any()
assert x.loc[x.h3,'fee_component_count'].eq(1).all()
assert x.loc[x.trial_state=='pending','trial'].isna().all()
print('样本、权重、结果与配对边界核对通过。')""")]
book=nb.v4.new_notebook(cells=cells,metadata={'kernelspec':{'name':'python3','display_name':'Python 3','language':'python'}})
with tempfile.TemporaryDirectory() as tmp:
 kernel=Path(tmp)/'kernels'/'dd';kernel.mkdir(parents=True)
 (kernel/'kernel.json').write_text(json.dumps(dict(argv=[sys.executable,'-m','ipykernel_launcher','-f','{connection_file}'],display_name='DaDaDa',language='python')))
 os.environ['JUPYTER_PATH']=tmp
 NotebookClient(book,timeout=600,kernel_name='dd',resources={'metadata': {'path': str(NOTEBOOKS)}}).execute()
nb.validate(book);nb.write(book,NOTEBOOKS/'analysis.ipynb')
