import pandas as pd,numpy as np,re
from pathlib import Path
from paths import DATASET, result_file
# Product-specific coding against one-based raw CSV record numbers, excluding header.
codes={}
def add(task,flags,b='',z=''):
 for m,ids in zip(['beijing','zhejiang'],[b,z]):
  for n in ids.split():
   assert m+n not in codes
   codes[m+n]=(task,flags)
add('手机核验','B','8 22 28 29 33 84 91 92','1 817')
add('手机核验','BR','20 21 31','69 97')
add('在网风险','I','7 23 90')
add('在网风险','K','30 63 105')
add('银行卡核验','B','64 65 119 120 123','823')
add('银行卡核验','BR','49 121 122')
add('身份核验','B','118 168','4')
add('企业身份','B','2 106 112')
add('企业身份','BR','111','89')
add('企业身份','K','161')
add('企业身份','D','3 143 145 174 185','70 819')
add('企业信用','S','','42 65')
add('企业信用','SK','','29')
add('企业信用','D','93 94 101 115 116 117 125 126 127','33')
add('涉诉执行','D','95 96 97 98 107 108 109 113 114 128 129 140','101 107 820')
add('担保融资','D','99 100 103 104 141')
add('个人信贷','S','181 182 183 184','2 5 6 8 10 28 32 56 60 66 68 79 84 86 88 90 99')
add('个人信贷','SK','167 186')
add('个人信贷','DK','','303')
add('反欺诈','S','89 178','9 15 38 71 76 95')
add('反欺诈','SK','177')
add('反欺诈','K','179')
rows=[]
for market in ['beijing','zhejiang']:
 a=pd.read_csv(DATASET / 'DaDaDa/data/raw_data' / (market+'.csv')).fillna('')
 for n,r in enumerate(a.to_dict('records'),1):
  i=market+str(n);isapi=r.get('type',r.get('data_type')) in ['API数据','API']
  m=re.fullmatch(r'(\d+(?:\.\d+)?)元/次',r['price'].strip())
  task,flags=codes.get(i,('',''))
  reason='非API' if not isapi else '非正元次或缺价' if not m or float(m[1])<=0 else '任务或输出证据未纳入' if not flags else '入样'
  e=r['description']+' '+r['detail'] if market=='beijing' else r['api_info'].split('返回参数说明')[-1]
  if '响应参数' in e:e=e.split('响应参数')[-1]
  rows.append(dict(id=i,market=market,title=r['title'],provider=r.get('company_name',''),price0=r['price'],Price=float(m[1]) if m else np.nan,filter=reason,task=task,flags=flags,evidence=re.sub(r'\s+',' ',e)[:350] if flags else ''))
s=pd.DataFrame(rows);s.to_csv(result_file('api_screen'),index=False)
a=s[s['filter']=='入样'].copy()
print(set(codes)-set(a.id));print(s.groupby(['market','filter']).size())
for k,v in zip('BRSIDK',['BinaryResult','Reason','Score','Interval','RawRecord','Class']):a[v]=a['flags'].str.contains(k).astype(int)
a['G']=a['flags'].map(dict(B='G1',BR='G2',I='G3',K='G3',S='G4',D='G5',SK='GM',DK='GM'))
a['lnP']=np.log(a.Price)
print(a.groupby(['market','G']).Price.agg(['size','mean','median','max']))
print(pd.crosstab(a.task,a.G))
print(a.nlargest(4,'Price')[['title','Price']])
a.to_csv(result_file('api'),index=False)
