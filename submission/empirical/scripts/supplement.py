from pathlib import Path
import pandas as pd,numpy as np
from scipy.optimize import linprog
from patsy import dmatrices
from paths import result_file
def read(n):return pd.read_csv(result_file(n))
def save(d,n):d.to_csv(result_file(n),index=False)
a,q,x,u,c=map(read,['leverage','pairs','international','audit','candidates'])
# Diagnostic median regression, same bootstrap draws as OLS
y,X=dmatrices('lnP~RawRecord+Score+Reason+Interval+C(market)+C(task)',a,return_type='dataframe')
rng=np.random.default_rng(42);bs=[];n,k=X.shape
for _ in range(999):
 i=rng.integers(n,size=n);M=X.values[i];v=y.values[i,0]
 if np.linalg.matrix_rank(M)<k:continue
 fit=linprog(np.r_[np.zeros(k),np.ones(n)],A_ub=np.vstack([np.c_[M,-np.eye(n)],np.c_[-M,-np.eye(n)]]),b_ub=np.r_[v,-v],bounds=[(None,None)]*k+[(0,None)]*n,method='highs')
 if fit.success:bs.append(fit.x[:k])
save(pd.DataFrame(bs,columns=X.columns),'bootstrap_median')
fields=['GRANULARITY','TEMPORAL','VOLUME','AUTHENTICITY','GEOGRAPHIC','FRESHNESS']
stats=[];cats=[]
for key,z,vs,groups in [('commercial',x[x.free==0],['trial','share','scale','length'],['market','status','category']),('H3',x[x.h3],['price','trial','lnP'],['market','price_mode','category']),('pairs',q,['same','fexplicit','fcount6','pcount6','dist','alt','flicense','plicense']+['f'+k for k in fields],['fmarket','pmarket']),('api',a,['Price','lnP','RawRecord','Score','Reason','Interval','BinaryResult','Class'],['market','G','task','flags']),('international',x,['license','Internal','Evaluation','Redistribution','Commercial','Training'],['market'])]:
 for v in vs:
  s=z[v];stats.append([key,v,len(s),s.count(),s.mean(),s.std(),s.median(),s.min(),s.max(),s.isna().mean()])
 for v in groups:
  for t,m in z[v].value_counts(dropna=False).items():cats.append([key,v,t,m])
save(pd.DataFrame(stats,columns='sample variable N valid mean sd median min max missing'.split()),'descriptives')
save(pd.DataFrame(cats,columns='sample variable category N'.split()),'frequencies')
save(pd.crosstab(u.market,u.status,margins=True).reset_index(),'audit_counts')
save(pd.crosstab(q.fmarket,q.pmarket,margins=True).reset_index(),'matrix')
save(a.groupby(['market','G']).Price.agg(['size','mean','median','std','min','max']).reset_index(),'api_prices')
save(a.groupby(['market','task','RawRecord']).Price.agg(['size','median','mean']).reset_index(),'support')
save(q.groupby(['f'+k for k in fields]).size().reset_index(name='N'),'combinations')
save(c[c.fid.isin(['aws1767','databricks836'])&c.pid.isin(['aws4332','datarade1251'])].assign(reason='country mismatch'),'mismatch')
near=[]
for i,j in [(20,22),(21,28),(31,29),(49,120),(111,112)]:
 b,t=[a.set_index('id').loc['beijing'+str(h)] for h in [i,j]]
 assert b.provider==t.provider and b.task==t.task and b.Reason>t.Reason
 near.append([i,j,b.provider,b.task,b.Price,t.Price,b.Price-t.Price,'未见同源和同授权的联合证明',False])
save(pd.DataFrame(near,columns=['detail','simple','provider','task','P_detail','P_simple','delta','exclusion','strict']),'near')
print(read('bootstrap_median').RawRecord.quantile([.025,.975]));print(read('near'));print(read('combinations'))
