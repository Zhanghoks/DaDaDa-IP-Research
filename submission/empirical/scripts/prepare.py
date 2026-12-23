from pathlib import Path
import subprocess,re,hashlib,json
import pandas as pd,numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from paths import DATASET, result_file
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
 for x in ['price','pricing_type','subscription_period','subscription_fee','fixed_fee','usage_based_cost']:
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
save(d.drop(columns=['description']),'audit')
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
for provider,g in x.groupby('provider'):
 f=g[g.free==1].index;c=g[g.free==0].index
 if not len(f)*len(c):continue
 st=(T[f]@T[c].T).toarray();sx=(V[f]@V[c].T).toarray()
 exact=np.equal.outer(x.key.values[f],x.key.values[c])
 for i,j in zip(*np.where(exact|(.65*st+.35*sx>=.35))):
  a,b=f[i],c[j]
  level='U'
  if exact[i,j] and x.marker[a] and not x.marker[b] and len(x.key[a])>=6:level='A'
  elif exact[i,j]:level='B'
  elif st[i,j]>=.55 and x.marker[a]:level='C'
  elif not set(x.key[a].split())&set(x.key[b].split()):level='F'
  pairs.append([x.id[a],x.id[b],provider,x.title[a],x.title[b],st[i,j],sx[i,j],level])
q=pd.DataFrame(pairs,columns=['fid','pid','provider','ftitle','ptitle','st','sx','level'])
save(q,'candidates');print(q.level.value_counts())
q=q.query("level=='A'").copy()
x['trial']=x.id.isin(q.pid).astype(int)
patterns=dict(GRANULARITY=r'(?:limited|subset of|selection of|fewer|reduced|excluded|removed|omitted|missing) (?:the |available |data )?(?:fields|columns|attributes|variables)|(?:fields|columns|attributes).{0,28}(?:excluded|removed|omitted|withheld)',
 TEMPORAL=r'(?:sample|trial|limited to|only|subset).{0,65}?(?:\d+[ -](?:day|week|month|year)s?\b|from (?:[a-z]+ )?\d{1,4}.{1,18}(?:through|to|until) )',
 VOLUME=r'(?:sample|trial|subset|limited to).{0,50}?\b\d[\d,.]*[km+]* (?:sample )?(?:rows|records|observations|cases|entries|lines)\b|\b\d[\d,.]*[km+]* (?:record|row)s? sample',
 AUTHENTICITY=r'\b(?:anonymi[sz]ed|de[- ]?identified|synthetic data|obfuscated|masked|redacted|pseudonymi[sz]ed)\b',
 GEOGRAPHIC=r'(?:limited to|only covers|restricted to) (?:the )?(?:us\b|usa\b|united states|uk\b|[a-z]+ (?:states|countries|regions|cities))',
 FRESHNESS=r'\b(?:static (?:sample|dataset|data set|snapshot)|(?:not|never|no longer) (?:be |frequently )?updated|no updates|\d+[ -](?:day|month|hour)s? (?:delay|lag)|delayed by \d+)')
rights=dict(Evaluation=r'(?:evaluation|testing|research|non[- ]production)(?: purposes)? only',Redistribution=r'no redistribution|may not (?:be )?redistribut|not (?:for|to be) (?:resale|redistribut)',Internal=r'internal (?:business )?use only',Commercial=r'non[- ]commercial (?:use|purposes)|commercial use (?:is )?(?:permitted|prohibited|allowed|not allowed)',Training=r'(?:may not|cannot|prohibited from).{0,35}train(?:ing)? (?:a |any )?(?:model|ai|machine)')
evidence=[]
for name,pat in (patterns|rights).items():
 s=x.description.str.replace(r'\s+',' ',regex=True)
 hits=s.str.extract('('+pat+')',flags=re.I,expand=False)
 x[name]=hits.notna().astype(int)
 for i,v in hits.dropna().items():
  j=s[i].index(v);evidence.append([x.id[i],name,v,s[i][max(0,j-65):j+len(v)+65]])
save(pd.DataFrame(evidence,columns=['id','code','hit','context']),'evidence')
x['count6']=x[list(patterns)].sum(axis=1);x['explicit']=(x.count6>0).astype(int)
x['license']=x[list(rights)].max(axis=1)
x['lnP']=np.log(x.price.where(x.status=='positive'))
x['h3']=x.status.eq('positive')&x.currency.eq('USD')&x.price_mode.isin(['subscription','one-off'])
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
save(q,'pairs');save(x.drop(columns=['description']),'international')
print(q.groupby(['fmarket','pmarket']).agg({'fid':'size','fcount6':'mean','provider':'nunique'}))
print(q.groupby('same')[['f'+k for k in patterns]+['fexplicit','pcount6','dist']].sum())
print(x[x.h3].groupby(['market','price_mode']).trial.agg(['size','sum']))
print(x.groupby('market').license.sum())
