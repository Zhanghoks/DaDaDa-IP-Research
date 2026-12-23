from pathlib import Path
import subprocess,re,hashlib,json
import pandas as pd,numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from paths import DATASET, EMPIRICAL, result_file
from disclosure import DIMENSIONS, encode
root=DATASET
commit='ead4f7f88f22933fcdc3a8bf2f239294a6cb6c3c'
assert subprocess.check_output(['git','-C',root,'rev-parse','HEAD']).decode().strip()==commit
D=root/'DaDaDa/data'
def save(d,name):d.to_csv(result_file(name),index=False)
blocks=[];hist=[];raw={};logs=[]
for f in sorted((D/'raw_data').glob('*.csv')):
 p=f.stem;g=D/'preprocess_data'/f.name
 for file in [f,g]:
  digest=hashlib.sha256(file.read_bytes()).hexdigest()
  assert digest==hashlib.sha256(subprocess.check_output(['git','-C',root,'show',commit+':'+str(file.relative_to(root))])).hexdigest()
  hist.append([str(file.relative_to(root)),digest])
 a=pd.read_csv(f,low_memory=False);b=pd.read_csv(g,low_memory=False);raw[p]=a
 a.index+=1
 u=a.drop_duplicates(['title','provider']) if p in ['aws','databricks','snowflake'] else a
 assert len(u)==len(b)
 k='url' if 'url' in u else 'cur_url'
 print(p,len(a),len(b),(u[k].fillna('').values!=b.url.fillna('').values).sum())
 assert (u[k].fillna('').values==b.url.fillna('').values).all()
 b['id']=[p+str(i) for i in u.index];b['market']=p
 logs.extend([[p,i,p+str(i) if i in u.index else 'official_title_provider_duplicate'] for i in a.index])
 for x in ['price','pricing_type','subscription_period','subscription_fee','fixed_fee','usage_based_cost','currency']:
  if x in u:b['raw_'+x]=u[x].values
 blocks.append(b)
save(pd.DataFrame(hist,columns=['path','sha256']),'hash');save(pd.DataFrame(logs,columns=['market','raw_index','result']),'lineage')
d=pd.concat(blocks,ignore_index=True)
d['provider0']=d.provider;d.provider=d.provider.fillna('').str.strip().str.lower().str.replace(r'\s+',' ',regex=True)
d['title']=d.title.fillna('');d.description=d.description.fillna('')
d['status']=np.select([(d.market=='beijing')&d.raw_price.isna(),(d.raw_pricing_type=='UPFRONT_COMMITMENT')&(d.price_mode=='free'),d.price_mode=='free',d.price_mode=='negotiation',d.price.gt(0)],['missing','ambiguous','free','negotiation','positive'],'ambiguous')
d['duplicate']=d.duplicated(['market','provider','title','description','price_mode','price'])
d['same_title']=d.duplicated(['market','provider','title'],keep=False)
d['cat']=d.category_aws.fillna('unknown').astype(str)
# Preserve fee components even when the official preprocessing selected a
# single mode. Snowflake's raw currency and subscription period are transposed
# in the upstream preprocessing code.
fees=d[['raw_subscription_fee','raw_fixed_fee','raw_usage_based_cost']].fillna(0)
d['fee_component_count']=fees.gt(0).sum(axis=1)
d['period_months']=pd.to_numeric(d.raw_subscription_period.where(d.market!='snowflake',d.raw_currency),errors='coerce')
d['computed_price']=np.where(d.price_mode=='subscription',d.raw_subscription_fee/d.period_months.replace(0,np.nan),np.nan)*12
d.loc[d.price_mode=='one-off','computed_price']=d.raw_fixed_fee
d['fee_type_consistent']=(
    (d.market.eq('aws')&d.raw_pricing_type.eq('UPFRONT_COMMITMENT'))|
    (d.market.eq('datarade')&d.raw_pricing_type.eq('paid'))|
    (d.market.eq('snowflake')&d.raw_pricing_type.eq('fixed'))
)
d['price_reconciled']=np.isclose(d.price,d.computed_price,rtol=1e-9,atol=1e-8)
save(d.drop(columns=['description','data_sample'],errors='ignore'),'audit')
print(d.groupby(['market','status']).size().unstack(),d.cat.nunique())
print(d.query("status=='positive'").groupby(['market','price_mode','currency']).size())
print(d.query("market=='snowflake'").groupby(['raw_pricing_type','status']).size())
print(d.query("market=='aws' and status=='ambiguous'")[['raw_subscription_fee','raw_subscription_period','raw_fixed_fee']])
print('dupes',d.groupby('market').duplicate.sum())
markets=['aws','databricks','datarade','snowflake']
x=d[d.market.isin(markets)&d.status.isin(['free','positive','negotiation'])&d.provider.ne('')&~d.duplicate].copy().reset_index(drop=True)
x['free']=x.status.eq('free').astype(int)
mark=r'\b(?:sample|trial|preview|demo|evaluation|lite)\b'
x['marker']=x.title.str.contains(mark,case=False)
def key(t):return ' '.join(re.findall(r'\w+',re.sub(r'\b(?:free|sample|trial|preview|demo|evaluation|lite|version|paid|full)\b',' ',t.lower().replace('_',' '))))
x['key']=x.title.map(key)
x['family']=x.provider+'|'+x.key.where(x.key.ne(''),x.id)
x['length']=np.log1p(x.description.str.len())
x['scale']=np.log(x.groupby('provider').id.transform('size'))
x['width']=np.log(x.groupby('family').id.transform('size'))
fc=x.groupby(['provider','family']).free.max().reset_index()
x['other']=x.provider.map(fc.groupby('provider').size())-1
x['share']=(x.provider.map(fc.groupby('provider').free.sum())-x.groupby('family').free.transform('max'))/x.other.replace(0,np.nan)
x['otherAny']=x.share.gt(0).astype(int)
def vec(s):return TfidfVectorizer(stop_words='english',ngram_range=(1,2),min_df=1).fit_transform(s)
T=vec(x.title);V=vec(x.title+' '+x.description.str[:1500])
pairs=[]
nonrecall=[]
rng=np.random.default_rng(42)
# Explicit description evidence can also recall a version when the title omits
# its marker; generic references to obtaining a sample do not suffice.
desc_trial=x.description.str.contains(
    r'\b(?:this|the) (?:free )?(?:listing|product|dataset|data set|version|offering|package) (?:is|provides|contains|includes) (?:a |the |only )?(?:free )?(?:sample|trial|preview)\b|\bthis (?:sample|trial) (?:dataset|data set|version|listing|product)\b',
    case=False,regex=True
)
for provider,g in x.groupby('provider'):
 f=g[g.free==1].index;c=g[g.free==0].index
 if not len(f)*len(c):continue
 st=(T[f]@T[c].T).toarray();sx=(V[f]@V[c].T).toarray()
 exact=np.equal.outer(x.key.values[f],x.key.values[c])
 recall=exact|(.65*st+.35*sx>=.35)
 low_f,low_c=np.where(~recall)
 if len(low_f):
  for k in rng.choice(len(low_f),size=min(3,len(low_f)),replace=False):
   nonrecall.append([x.id[f[low_f[k]]],x.id[c[low_c[k]]],provider,'not_recalled',float(st[low_f[k],low_c[k]]),float(sx[low_f[k],low_c[k]])])
 for i,j in zip(*np.where(recall)):
  a,b=f[i],c[j]
  level='U'
  if exact[i,j] and (x.marker[a] or desc_trial[a]) and not x.marker[b] and not desc_trial[b] and len(x.key[a])>=6:level='A'
  elif exact[i,j]:level='B'
  elif st[i,j]>=.55 and (x.marker[a] or desc_trial[a]):level='C'
  elif not set(x.key[a].split())&set(x.key[b].split()):level='F'
  pairs.append([x.id[a],x.id[b],provider,x.title[a],x.title[b],st[i,j],sx[i,j],level])
candidates=pd.DataFrame(pairs,columns=['fid','pid','provider','ftitle','ptitle','st','sx','level'])
# Two already inspected country mismatch examples have affirmative conflict
# evidence; other non-exact candidates remain unresolved, not negatives.
known_conflicts={('aws1767','aws4332'),('databricks'+str(836),'datarade1251')}
candidates['decision']='pending'
candidates['reason']='标题或文本候选尚不足以确认版本'
confirmed=candidates.level.eq('A')&candidates.sx.ge(.40)
candidates.loc[confirmed,['decision','reason']]=['confirmed_rule','同一供方、核心标题、单侧试用明示且标题描述相似度不低于0.40']
candidates.loc[candidates.level.eq('A')&~confirmed,'reason']='低文本相似度，需复核产品内容'
for fid,pid in known_conflicts:
 candidates.loc[candidates.fid.eq(fid)&candidates.pid.eq(pid),['decision','reason']]=['rejected','已核对标题地域对象冲突']
assisted=pd.read_csv(EMPIRICAL/'pair_assisted_review.csv',keep_default_na=False)
for row in assisted[assisted.assisted_state.eq('conflict')].itertuples():
 candidates.loc[candidates.fid.eq(row.fid)&candidates.pid.eq(row.pid),['decision','reason']]=['rejected',row.assisted_reason]
candidates['review_source']='确定性目录规则及单来源辅助复核'
for side in ['f','p']:
 ids=x.set_index('id')
 candidates[side+'description_sha256']=candidates[side+'id'].map(ids.description.map(lambda t:hashlib.sha256(t.encode()).hexdigest()))
 candidates[side+'market']=candidates[side+'id'].map(ids.market)
save(candidates,'candidates')
# Fixed-seed review deliverable: a stratified sample of each evidence group
# plus below-recall candidates. No self-assessed precision is fabricated.
review=[]
for (tier,decision),group in candidates.groupby(['level','decision']):
 review.append(group.sample(min(75,len(group)),random_state=42)[['fid','pid','provider','level','st','sx']])
review.append(pd.DataFrame(nonrecall,columns=['fid','pid','provider','level','st','sx']))
qc=pd.concat(review,ignore_index=True)
# Retain reviewed examples even if the new stratification changes their draw.
extra=candidates.merge(assisted[['fid','pid']],on=['fid','pid'])[['fid','pid','provider','level','st','sx']]
qc=pd.concat([qc,extra],ignore_index=True).drop_duplicates(['fid','pid'])
qc=qc.merge(assisted[['fid','pid','assisted_state','assisted_reason','checked_fields']],on=['fid','pid'],how='left')
qc['review_status']='awaiting_independent_review'
save(qc,'pair_qc')
q=candidates[candidates.decision.eq('confirmed_rule')].copy()
pending=set(candidates.loc[candidates.decision.eq('pending')&candidates.level.isin(['A','B','C']),'pid'])
x['trial_state']=np.select([x.free.eq(1),x.id.isin(q.pid),x.id.isin(pending)],['free_listing','confirmed_rule','pending'],'not_observed')
x['trial']=x.trial_state.map({'confirmed_rule':1.,'not_observed':0.})
x['trial_all_zero']=x.trial_state.eq('confirmed_rule').astype(int)
x['trial_all_one']=x.trial_state.isin(['confirmed_rule','pending']).astype(int)
evidence,rights=encode(x)
save(evidence,'evidence');save(rights,'rights')
patterns=DIMENSIONS
x['lnP']=np.log(x.price.where(x.status=='positive'))
x['h3_broad']=x.status.eq('positive')&x.currency.eq('USD')&x.price_mode.isin(['subscription','one-off'])
x['h3_price']=x.h3_broad&x.fee_component_count.eq(1)&x.fee_type_consistent&x.price_reconciled
x['h3']=x.h3_price&x.trial.notna()
x['category']=x.cat.where(x.cat.map(x.cat.value_counts())>=30,'Other')
for name,txt in [('dist',x.description.str.replace(mark,' ',case=False,regex=True)),('alt',x.title)]:
 c=x[x.free==0];M=vec(txt.loc[c.index]);out={}
 for _,idx in c.groupby('provider').indices.items():
  if len(idx)<2:continue
  A=(M[idx]@M[idx].T).toarray()
  fam=c.family.values[idx];mask=np.not_equal.outer(fam,fam)
  for j,k in enumerate(idx):
   if mask[j].any() and M[k].nnz:out[c.id.iloc[k]]=1-A[j,mask[j]].mean()
 x[name]=x.id.map(out)
y=x.set_index('id')
for k in ['market','length','count6','explicit','license',*patterns]:
 q['f'+k]=q.fid.map(y[k]);q['p'+k]=q.pid.map(y[k])
for k in ['category','family','scale','width','dist','alt']:q[k]=q.pid.map(y[k])
q['same']=(q.fmarket==q.pmarket).astype(int)
q['weight']=1/q.groupby('family').fid.transform('size')
q['exclusive6']=sum((q['f'+name]==1)&(q['p'+name]==0) for name in patterns)
save(q,'pairs');save(x.drop(columns=['description','data_sample'],errors='ignore'),'international')
print(q.groupby(['fmarket','pmarket']).agg({'fid':'size','fcount6':'mean','provider':'nunique'}))
print(q.groupby('same')[['f'+k for k in patterns]+['fexplicit','pcount6','dist']].sum())
print(x[x.h3].groupby(['market','price_mode']).trial.agg(['size','sum']))
print(x.groupby('market').license.sum())
