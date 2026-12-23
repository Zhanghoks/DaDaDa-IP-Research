from pathlib import Path
import pandas as pd,numpy as np
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
font=next((f for f in ['PingFang SC','Heiti TC','Songti SC','Noto Sans CJK SC','Microsoft YaHei','SimHei'] if f in set(font_manager.get_font_names())),None)
if not font:raise ValueError('Install Noto Sans CJK SC')
plt.rcParams.update({'font.family':font,'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':'#91a2aa','text.color':'#18354a','axes.labelcolor':'#18354a','xtick.color':'#18354a','ytick.color':'#18354a','svg.hashsalt':'dd','axes.unicode_minus':False})
from paths import FIGURES, result_file
FIGURES.mkdir(exist_ok=True)
def finish(f,n):
 f.tight_layout()
 for fmt in ['png','svg','pdf']:f.savefig(FIGURES / f'{n}.{fmt}',dpi=240,bbox_inches='tight',metadata={'Date':None} if fmt=='svg' else {})
 plt.close(f)
d=pd.read_csv(result_file('margins'))
f,ax=plt.subplots(figsize=(7.5,2.6));ax.grid(axis='x',color='#d6e0e2');ax.axvline(0,color='#718697')
for i,r in d.iterrows():
 ax.plot([r.lo,r.hi],[i,i],lw=2,color='#16857a');ax.scatter(r.b,i,s=60,color='#143a54',zorder=4);ax.text(.92,i,f'{r.b:.3f}  [{r.lo:.3f}, {r.hi:.3f}]',va='center',fontsize=10)
ax.set(yticks=range(3),yticklabels=[f'P{i}   距离 {v:.3f}' for i,v in zip([25,50,75],d.dist)],ylim=(2.5,-.5),xlim=(-.08,1.45),xticks=np.arange(0,1,.2),xlabel='同平台减跨平台的条件声明数差异（维）')
finish(f,'margins')
a=pd.read_csv(result_file('api'))
f,ax=plt.subplots(figsize=(7.5,3.1));ax.set_yscale('log');ax.grid(axis='y',color='#dae3e4');rng=np.random.default_rng(42)
for j,(m,label,color) in enumerate([('beijing','北京','#183e60'),('zhejiang','浙江','#c16032')]):
 for i,g in enumerate(['G1','G2','G3','G4','G5','GM']):
  s=a[(a.market==m)&(a.G==g)].Price;x=i+(j-.5)*.36
  if len(s):
   ax.scatter(x+rng.uniform(-.115,.115,len(s)),s,s=22,alpha=.65,color=color,label=label if i==0 else None,zorder=3)
   ax.plot([x-.14,x+.14],[s.median()]*2,color=color,lw=2.5)
ax.set(xticks=range(6),xticklabels=['G1 核验','G2 原因','G3 分类','G4 评分','G5 明细','GM 组合'],ylabel='挂牌价（元／次，对数轴）',yticks=[.05,.1,.3,1,5,10,50,150],yticklabels=['0.05','0.1','0.3','1','5','10','50','150']);ax.legend(ncol=2,frameon=False,loc='upper left')
finish(f,'prices')
