import pandas as pd,numpy as np,statsmodels.api as sm,statsmodels.formula.api as sf
from pathlib import Path
from sklearn.linear_model import LogisticRegression
import scipy.stats as st
from paths import result_file
def read(n):return pd.read_csv(result_file(n),low_memory=False)
def save(d,n):d.to_csv(result_file(n),index=False)
x,q,a=map(read,['international','pairs','api'])
rows=[];diag=[]
def fit(name,z,form,typ='linear',w=None,cl=True):
 z=z.reset_index(drop=True);weights=np.ones(len(z)) if w is None else z[w]
 opts=dict(cov_type='cluster',cov_kwds=dict(groups=z.provider),use_t=True) if cl else dict(cov_type='HC3')
 if typ=='Poisson':
  # Weighted estimating equations, provider sandwich computed below
  m=sf.glm(form,z,family=sm.families.Poisson(),freq_weights=weights).fit(maxiter=150)
  X=m.model.exog;mu=m.fittedvalues.to_numpy();W=np.asarray(weights)
  B=np.linalg.pinv(X.T@((W*mu)[:,None]*X))
  U=pd.DataFrame(X*(W*(m.model.endog-mu))[:,None]).groupby(z.provider).sum().values
  g=len(U);n,k=X.shape
  cov=B@U.T@U@B*g/(g-1)*(n-1)/(n-k);se=np.sqrt(np.maximum(0,cov.diagonal()))
  p=2*st.t.sf(abs(m.params/se),g-1);crit=st.t.ppf(.975,g-1);r2=1-m.deviance/m.null_deviance
  diag.append([name,m.converged,m.pearson_chi2/m.df_resid,max(abs(m.params)),np.linalg.cond(X.T@((W*mu)[:,None]*X))])
 elif typ=='Huber':m=sf.rlm(form,z).fit(cov='H1');r2=np.nan
 elif typ=='Q50':m=sf.quantreg(form,z).fit(q=.5,max_iter=10000);r2=m.prsquared
 else:m=sf.wls(form,z,weights=weights).fit(**opts);r2=m.rsquared
 if typ!='Poisson':
  crit=st.t.ppf(.975,z.provider.nunique()-1) if cl else st.norm.ppf(.975)
  if cl:
   # Form the cluster sandwich as a Gram matrix of cluster influences.
   # This avoids cancellation producing negative diagonal entries for
   # singleton/fixed-effect nuisance coefficients on some BLAS builds.
   X=m.model.exog
   weighted_scores=X*(np.asarray(weights)*m.resid.to_numpy())[:,None]
   cluster_scores=pd.DataFrame(weighted_scores).groupby(z.provider).sum().to_numpy()
   influence=cluster_scores@np.asarray(m.normalized_cov_params)
   g=len(cluster_scores);n,k=X.shape
   correction=g/(g-1)*(n-1)/(n-k)
   cov=(influence.T@influence)*correction
   se=np.sqrt(np.diag(cov))
   # A near-zero sandwich variance cannot justify a valid t statistic.
   se=np.where(se<1e-10,np.nan,se)
   p=2*st.t.sf(abs(m.params.to_numpy()/se),g-1)
  else:
   se=m.bse;p=m.pvalues;cov=m.cov_params().values
 X=m.model.exog
 assert len(z)==len(X) and np.linalg.matrix_rank(X)==X.shape[1],(name,X.shape,np.linalg.matrix_rank(X))
 for t,b,s,v in zip(m.params.index,m.params,se,p):
  status='estimated' if np.isfinite(s) and s>0 and np.isfinite(v) else 'variance_degenerate'
  rows.append([name,t,b,s,v,b-crit*s,b+crit*s,len(z),z.provider.nunique(),z.provider.isna().sum(),r2,form,typ,w,'provider' if cl else {'Q50':'kernel','Huber':'H1'}.get(typ,'HC3'),status])
 return m,cov
hpool=x.query('free==0 and other>0');h=hpool[hpool.trial.notna()];j=x[x.h3]
for v in ['share','otherAny']:fit('H1'+v,h,'trial~'+v+'+scale+C(market)+C(category)')
for label,column in [('H1pending0','trial_all_zero'),('H1pending1','trial_all_one')]:
 fit(label,hpool.assign(trial=hpool[column]),'trial~share+scale+C(market)+C(category)')
for label,t in [('H3',j),('annual',j[j.price_mode=='subscription']),('once',j[j.price_mode=='one-off'])]:
 fit(label,t,'lnP~trial+scale+C(market)+C(category)+C(price_mode)')
fit('H3FE',j,'lnP~trial+C(provider)+C(market)+C(category)+C(price_mode)')
for label,column in [('H3pending0','trial_all_zero'),('H3pending1','trial_all_one')]:
 pool=x[x.h3_price]
 fit(label,pool.assign(trial=pool[column]),'lnP~trial+scale+C(market)+C(category)+C(price_mode)')
fit('H3broad',x[x.h3_broad&x.trial.notna()],'lnP~trial+scale+C(market)+C(category)+C(price_mode)')
q['retail']=q.category.str.startswith('Retail').astype(int);q['net']=q.fcount6-q.pcount6;q['nona']=q.fcount6-q.fAUTHENTICITY
base='~same+flength+plength+scale+width+retail'
fe='~same+flength+plength+scale+width+C(fmarket)+C(pmarket)+C(category)'
top=q.provider.value_counts().index
for label,z,v,w in [('H2',q,'fcount6','weight'),('unit',q,'fcount6',None),('noMask',q,'nona','weight'),('top1',q[~q.provider.isin(top[:1])],'fcount6','weight'),('top5',q[~q.provider.isin(top[:5])],'fcount6','weight')]:
 fit(label,z,v+base,'Poisson',w)
fit('noMaskLinear',q,'nona'+fe,w='weight')
fit('platformP' ,q,'fcount6'+base+'+C(fmarket)+C(pmarket)','Poisson','weight')
for v in ['fcount6','fexplicit','net','exclusive6']:fit('FE'+v,q,v+fe,w='weight')
z=q.dropna(subset=['dist','alt']).copy()
Z=pd.get_dummies(z[['flength','plength','width','scale','category','fmarket','pmarket']],dtype=float)
prob=LogisticRegression(max_iter=3000).fit(Z,z.same).predict_proba(Z)[:,1]
z['propensity']=prob;z['ipw']=z.weight/np.where(z.same==1,prob,1-prob).clip(.05,.95)
save(z,'interaction_sample')
for label,t in [('X',z),('IPW',z),('family',z.sort_values(['family','sx'],ascending=[True,False]).drop_duplicates('family')),('providerFE',z),('title',z),('drop1',z[~z.provider.isin(top[:1])]),('drop5',z[~z.provider.isin(top[:5])])]:
 form='fcount6'+base.replace('same','same*'+('alt' if label=='title' else 'dist'))
 if label=='providerFE':form=form.replace('+scale+width+retail','+C(provider)+width')
 m,cov=fit(label,t,form,w='ipw' if label=='IPW' else None if label=='family' else 'weight')
 if label=='X':
  effects=[]
  for v in z.dist.quantile([.25,.5,.75]):
   L=np.array([1 if i=='same' else v if i=='same:dist' else 0 for i in m.params.index])
   b=L@m.params;s=np.sqrt(L@cov@L);k=st.t.ppf(.975,z.provider.nunique()-1)
   effects.append([v,b,s,b-k*s,b+k*s])
  save(pd.DataFrame(effects,columns=['dist','b','se','lo','hi']),'margins')
save(pd.DataFrame(diag,columns=['model','converged','dispersion','maxcoef','condition']),'poisson')
form='lnP~RawRecord+Score+Reason+Interval+C(market)+C(task)'
m,_=fit('H4',a,form,cl=False)
X=m.model.exog;y=m.model.endog
a['hat']=np.diag(X@np.linalg.pinv(X));a['overlap']=a.groupby(['market','task']).RawRecord.transform('nunique')==2
save(a,'leverage')
fit('G',a,'lnP~C(G)+C(market)+C(task)',cl=False)
fit('binary',a,form.replace('RawRecord','RawRecord+BinaryResult'),cl=False)
for typ in ['Huber','Q50']:fit(typ,a,form,typ,cl=False)
fit('cap',a[a.Price<=100],form,cl=False)
loo=[]
for i in range(len(a)):
 ix=np.arange(len(a))!=i;b,_,rank,_=np.linalg.lstsq(X[ix],y[ix],rcond=None)
 loo.append([a.id.iloc[i],rank,b[list(m.params.index).index('RawRecord')] if rank==X.shape[1] else np.nan])
save(pd.DataFrame(loo,columns=['excluded','rank','RawRecord']),'loo')
a['cell']=a.market+'-'+a.task
fit('overlap',a[a.overlap],'lnP~RawRecord+C(cell)',cl=False)
# In Beijing-only data Score is fully absorbed by task indicators.
fit('BJ',a[a.market=='beijing'],form.replace('+Score',''))
rng=np.random.default_rng(42);bs=[]
for _ in range(999):
 i=rng.integers(len(a),size=len(a));b,_,rank,_=np.linalg.lstsq(X[i],y[i],rcond=None)
 if rank==X.shape[1]:bs.append(b)
save(pd.DataFrame(bs,columns=m.params.index),'bootstrap')
out=pd.DataFrame(rows,columns=['model','term','b','se','p','lo','hi','N','providers','missing_provider','fit','formula','type','weights','SE','inference_status'])
save(out,'coefficients')
print(out[out.term.isin(['share','trial','otherAny','same','same:dist','same:alt','RawRecord','Reason','Score','Interval','BinaryResult'])][['model','term','b','se','p','N','providers','fit']].round(4).to_string(index=False))
print(diag,len(bs),a.hat.max(),a.overlap.sum())