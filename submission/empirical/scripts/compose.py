import re,json,sys
import numpy as np,pandas as pd
from pathlib import Path
from paths import MANUSCRIPT, MARKDOWN, RESEARCH, RESULTS, result_file
def read(n):return pd.read_csv(result_file(n),low_memory=False)
u,l,x,q,c,a,s,m,h,near,z,boot,bm,loo=map(read,'audit lineage international pairs candidates leverage api_screen coefficients poisson near interaction_sample bootstrap bootstrap_median loo'.split())
m=m.set_index(['model','term']);h=h.set_index('model')
def r(k,t):return m.loc[(k,t),:]
def n(v):return f'{v:,}'
def f(v):return f'{v:.3f}' if pd.notna(v) else '—'
def ci(b,fn=lambda x:x):return '['+f(fn(b.lo))+', '+f(fn(b.hi))+']'
def pct(v):return f'{v:.1%}'
def quant(v):return '['+', '.join(map(f,v.quantile([.025,.975])))+']'
def t(title,cols,rows,note):
 lines=[cols.split('/'),*list(rows)];assert all(len(i)==len(lines[0]) for i in lines),title
 lines.insert(1,['---']*len(lines[0]))
 return title+'\n\n'+'\n'.join('| '+' | '.join(map(str,row))+' |' for row in lines)+'\n\n注　'+note+' 来源：DaDaDa，本文整理。'
def reg(title,items,note):
 rows=[]
 for name,k,v in items:
  b=r(k,v);star='***' if b.p<.01 else '**' if b.p<.05 else '*' if b.p<.1 else ''
  rows.append([name,f(b.b)+star,f(b.se),'<.001' if b.p<.001 else f(b.p),int(b.N),int(b.providers),f(b.fit)])
 return t(title,'变量或规格/系数/标准误/p/N/供方/拟合',rows,note+' *、**、*** 分别表示双侧 p 小于 0.10、0.05、0.01。')
h1=r('H1share','share');h2=r('H2','same');fe=r('FEfcount6','same');h3=r('H3','trial');h4=r('H4','RawRecord');inter=r('X','same:dist');med=r('Q50','RawRecord')
p=q[q.same==1];o=q[q.same==0];j=x[x.h3];v=a[a.overlap];D=q.fcount6-q.pcount6
names=dict(aws='AWS',beijing='北京',databricks='Databricks',datarade='Datarade',guangzhou='广州',guiyang='贵阳',shanghai='上海',snowflake='Snowflake',zhejiang='浙江',All='合计')
b=dict(N=n(len(u)),Q=len(q),A=len(a),raw=n(len(l)),drop=n(len(l)-len(u)),dup=u.duplicate.sum(),miss=(u.status=='missing').sum(),zero=len(u.query("market=='beijing' and status=='ambiguous'")),up=len(u.query("market=='aws' and status=='ambiguous'")),bad=len(read('mismatch')),intl=n(len(x)),comm=n((x.free==0).sum()),nf=q.fid.nunique(),npd=q.pid.nunique(),families=q.family.nunique(),prov=q.provider.nunique(),top=pct(q.provider.value_counts(normalize=True).max()),cross=len(o),dbdr=len(o.query("fmarket=='databricks' and pmarket=='datarade'")),same=len(p),awsaws=(p.fmarket=='aws').sum(),switch=q.groupby('provider').same.nunique().gt(1).sum(),noother=len(x.query('free==0 and other==0')),h1pp=f(h1.b*10),h1ci=ci(h1,lambda x:10*x),zeroPct=pct((q.fcount6==0).mean()),both=(q.fcount6>=2).sum(),more=(D>0).sum(),equal=(D==0).sum(),less=(D<0).sum(),disp=f(h.loc['H2','dispersion']),irr=f(np.exp(h2.b)),irrci=ci(h2,np.exp),crossmean=f(o.fcount6.mean()),samemean=f(p.fcount6.mean()),cond='%.2e'%h.loc['platformP','condition'],cond2='%.2e'%h.loc['noMask','condition'],h2fe=f(fe.b),h2feci=ci(fe),inter=f(inter.b),interci=ci(inter),ps0=f(z[z.same==0].propensity.mean()),ps1=f(z[z.same==1].propensity.mean()),h3ratio=f(np.exp(h3.b)),h3ci=ci(h3,np.exp),within=f(r('H3FE','trial').b),ab=n(len(s)),api0=(s['filter']!='非API').sum(),api1=(~s['filter'].isin(['非API','非正元次或缺价'])).sum(),aout=(~s['filter'].isin(['非API','非正元次或缺价','入样'])).sum(),amean=f(a.Price.mean()),amed=f(a.Price.median()),maxp=f(a.Price.max()),cells=v.groupby(['market','task']).ngroups,overlap=len(v),zraw=v.query("market=='zhejiang' and task=='个人信贷'").RawRecord.sum(),g1=(a.G=='G1').sum(),g1z=len(a.query("market=='zhejiang' and G=='G1'")),h4ratio=f(np.exp(h4.b)),h4ci=ci(h4,np.exp),hub=f(r('Huber','RawRecord').b),medb=f(med.b),medci=ci(med),B=999,ok=len(boot),boot=quant(boot.RawRecord),bootmed=quant(bm.RawRecord),hat=f(a.hat.max()),loomin=f(loo.RawRecord.min()),loomax=f(loo.RawRecord.max()),ovb=f(r('overlap','RawRecord').b),strict=near.strict.sum(),z69=f(a.set_index('id').Price['zhejiang69']),z97=f(a.set_index('id').Price['zhejiang97']),license=x.license.sum(),licq=q.flicense.sum(),refs=(MARKDOWN / 'references.md').read_text().strip())
b.update(
 assisted=int(read('pair_qc').assisted_state.notna().sum()), pending=int(x.trial_state.eq('pending').sum()), observed=int(x.trial_state.eq('confirmed_rule').sum()),
 notObserved=int(x.trial_state.eq('not_observed').sum()), qc=len(read('pair_qc')),
 h3broad=int(x.h3_broad.sum()), h3strict=int(x.h3_price.sum()), h3n=len(j),
 h3once=f(r('once','trial').b), h3onceci=ci(r('once','trial')),
 h3annual=f(r('annual','trial').b), h3annualci=ci(r('annual','trial')),
 h3feci=ci(r('H3FE','trial')), h1pending0=f(r('H1pending0','share').b*10),
 h1pending1=f(r('H1pending1','share').b*10),
 exclusive=int(q.exclusive6.gt(0).sum()), exclusiveBeta=f(r('FEexclusive6','same').b),
 exclusiveCI=ci(r('FEexclusive6','same')),
 granular=int(q.fGRANULARITY.sum()), geo=int(q.fGEOGRAPHIC.sum()),
 ageAuth=int((q.fAUTHENTICITY.eq(1)&q.pAUTHENTICITY.eq(1)).sum()),
 ipwExtreme=int(((z.propensity<.05)|(z.propensity>.95)).sum()), ipwn=len(z),
 apiNonTask=int(s['filter'].eq('非目标任务').sum()), apiUnknown=int(s['filter'].eq('输出证据不足').sum()),
 apiConflict=int(s['filter'].eq('任务与响应冲突').sum()), apiDuplicate=int(s['filter'].eq('重复挂牌').sum()),
 hatTitle=a.loc[a.hat.idxmax(),'title'], hatId=a.loc[a.hat.idxmax(),'id'],
 medianBootN=len(bm), h4b=f(h4.b), h4p=f(h4.p), h4cluster=f(r('BJ','RawRecord').b),
 h4providerMissing=int(a.provider.isna().sum()), h4ovci=ci(r('overlap','RawRecord')),
 cohortCounts=len(read('rights').loc[lambda df:df.state.ne('unknown'),'id'].unique()),
)
for (mode,tr),g in j.groupby(['price_mode','trial']):b[mode[:3]+str(int(tr))]=n(int(g.price.median()))
b['audit']=t('表 1　九个市场原始规模与标准化挂牌的价格状态','市场/原始/免费/正价/面议/缺失/歧义/标准化',[[names[i.market],len(l) if i.market=='All' else (l.market==i.market).sum(),i.free,i.positive,i.negotiation,i.missing,i.ambiguous,i.All] for i in read('audit_counts').itertuples()],'各状态互斥，单位为条。正价沿用原币种与计价口径，仅汇总数量。')
b['levels']=t('表 2　候选版本的证据分层','等级/候选对数/规则确认/待定/明确冲突',[[k,(c.level==k).sum(),((c.level==k)&c.decision.eq('confirmed_rule')).sum(),((c.level==k)&c.decision.eq('pending')).sum(),((c.level==k)&c.decision.eq('rejected')).sum()] for k in 'ABCUF'],f'召回 {len(c):,} 对。固定种子复核材料共 {b["qc"]} 对，含未召回项。规则分层与独立人工裁定相互区别。')
b['markets']=t('表 3　国际市场的供给与配对流向','市场/有效/商业/免费/供方/同端/跨端/被配',[[names[k],len(g),len(g)-g.free.sum(),g.free.sum(),g.provider.nunique(),(p.fmarket==k).sum(),(o.fmarket==k).sum(),int(g.trial.sum())] for k,g in x.groupby('market')],'同端、跨端按免费入口计对，被配为有试用的商业挂牌数。供方跨市场可重复。AWS 全称 AWS Data Exchange。')
b['h1tab']=reg('表 4　其他产品族免费供给与试用匹配概率',[('免费族占比','H1share','share'),('另有免费族','H1otherAny','otherAny'),('待定全置0','H1pending0','share'),('待定全置1','H1pending1','share')],'各行分别为线性概率模型，含规模、市场与类别固定效应，参照 AWS、汽车类。供应商聚类，拟合为 R²。')
b['dimensions']=t('表 5　两端描述的维度命中与渠道分布','声明类别/同平台免费/跨平台免费/免费合计/商业合计',[[label,p['f'+k].sum(),o['f'+k].sum(),q['f'+k].sum(),q['p'+k].sum()] for k,label in zip(['GRANULARITY','TEMPORAL','VOLUME','AUTHENTICITY','GEOGRAPHIC','FRESHNESS','explicit'],['字段','时间','容量','脱敏或合成','地域','更新','至少一项'])],f'按 {len(q)} 对计次，同平台 {len(p)} 对，跨平台 {len(o)} 对。单对可命中多类。')
b['h2tab']=reg('表 6　同平台与免费端公开声明的条件关联',[(lab,k,'same') for lab,k in zip(['计数基准','逐对等权','平台线性','至少一类','版本内净差','去真实性','免费端独有'],['H2','unit','FEfcount6','FEfexplicit','FEnet','noMaskLinear','FEexclusive6'])],'各行均列同平台相对跨平台的系数。前两行 Poisson，无平台效应，拟合为偏差解释率。其余为两端平台及类别固定效应线性模型，拟合为 R²。除逐对等权外族等权，供应商聚类。')
b['h3tab']=reg('表 7　试用安排与美元挂牌价对数',[(lab,k,'trial') for lab,k in zip(['合并','年订阅','一次性','供应商内','待定全置0','待定全置1','宽价格口径'],['H3','annual','once','H3FE','H3pending0','H3pending1','H3broad'])],'OLS，基准为未匹配。均控制市场与类别，合并和供应商内控制计费（一次性为基准）。供应商内行以供应商固定效应替换规模；末三行分别为状态与价格敏感性。供应商聚类，拟合为 R²。')
b['fig1']='![图 1　组合文本距离与同平台差异](../empirical/figures/margins.png)\n\n注　'+f'N = {len(z)}。横线为供应商聚类 95% 区间，P 为样本百分位。来源：DaDaDa，本文计算。'
b['fig2']='![图 2　两地按次挂牌价在各交付类型内的分布](../empirical/figures/prices.png)\n\n注　'+f'N = {len(a)}。点代表挂牌，横线为组内中位数，水平扰动仅用于分辨重叠。来源：DaDaDa，本文计算。'
b['gtable']=t('表 8　按交易所和交付类型划分的挂牌价格','交易所/类型/项数/均值/中位数/最小值/最大值',[[names[i.market],i.G,i['size'],*[f(i[k]) for k in ['mean','median','min','max']]] for _,i in read('api_prices').iterrows()],f'N = {len(a)}，单位为元／次。未观察的交易所×类型组合不补零。')
b['h4tab']=reg('表 9　金融接口输出与按次挂牌价对数',[(label,'H4',k) for label,k in zip(['明细','评分','不一致原因','区间'],['RawRecord','Score','Reason','Interval'])]+[('核验判断¹','binary','BinaryResult')],'OLS，HC3，含交易所和任务固定效应，参照北京、个人信贷及相应特征未命中。¹ 另在上述模型加入核验判断。拟合为 R²，供方只统计名称可见者。')
b['near']=t('表 10　同一供应商相近任务的简详版对照','任务/详版行/简版行/详价/简价/价差',[[lab,i.detail,i.simple,f(i.P_detail),f(i.P_simple),f(i.delta)] for lab,i in zip(['移动三要素','联通三要素','电信三要素','银行卡四要素','企业法人四要素'],near.itertuples())],f'北京原始表 {len(near)} 组，详减简，元／次。均未计入严格配对。')
b['flow']=t('表 D1　接口记录筛选去向','市场/非接口/非正按次或缺价/非目标/证据不足/冲突/重复/入样',[[names[k],*[sum(g['filter']==v) for v in ['非API','非正元次或缺价','非目标任务','输出证据不足','任务与响应冲突','重复挂牌','入样']]] for k,g in s.groupby('market')],f'两地原始记录合计 {len(s)} 条。')
rights=read('rights').drop_duplicates(['id','right','state'])
b['rightsTable']=t('表 F5　国际挂牌的使用许可状态覆盖','用途/允许/禁止/附条件/未知',[[name,*[int((group.state==state).sum()) for state in ['allowed','prohibited','conditional','unknown']]] for name,group in rights.groupby('right')],f'每类分母均为 {len(x):,} 条。仅根据可定位文字编码。')

b['dictionary']=t('表 C1　来源字段与用途','字段/含义及来源/缺失与使用边界',[
['title, description','标准化标题与描述，版本和声明识别','缺文按无命中，空核心名不配对'],
['provider, company_name','国际供应商、北京企业名称','空名保留未知，浙江不补名'],
['url, cur_url','商品网址，校验行对应','不作为跨市场同源依据'],
['category_aws','官方映射的统一类别','空值单列，低频并入其他'],
['price_mode, currency','收费方式与货币','计价不明不进美元模型'],
['price, pricing_type','原价文本、标准金额及原始收费类型','北京空值与预付冲突优先覆盖'],
['subscription_fee, subscription_period','订阅费与周期，核查年化金额','无有效期限不自行推算'],
['type, data_type','北京及浙江原始产品类型','只认明确 API'],
['detail, api_info','北京详情及浙江响应说明','缺少可定位输出不推测']
],f'覆盖 {len(u):,} 条标准化挂牌及对应原始文件，各市场字段不完全相同。')
b['variables']=t('表 E1　核心构念、代码列与操作规则','中英文变量/计算及代码列/样本、范围与缺失',[
['试用 HasFreeVersion','trial_state，规则确认、待定、未观察；trial 为数值变量','商业，1/0，待定缺失'],
['供给 ProviderFreeShare','share，其他族有免费者占比','商业，0至1，无其他族缺失'],
['同平台 SamePlatform','same，两端 market 相同','A级，0/1，须两端齐全'],
['显性声明 ExplicitBoundary','fexplicit，免费端至少命中一类','A级，0/1，未见记0'],
['维度 DimensionCount','fcount6、pcount6，描述六类之和','A级各端，0至6，无命中记0'],
['组合距离 PairDissim','dist，商业描述对其他族平均距离；alt 换标题','A级，0至1，缺比较对象留空'],
['许可 Usage','rights 按八类用途分允许、禁止、附条件、未知；license 为任一命中','国际，分类；未检出保持未知'],
['交付 DeliveryGranularity','G，按业务返回与组合分类','接口，G1至G5或GM，未知排除'],
['明细 RawRecord','D，可复用的主体、事件或账户记录','接口，0/1，未识别记0'],
['核验 BinaryResult','B，核心返回匹配与否','接口，0/1，查无不单分'],
['评分 Score','S，返回量化分值或指数','接口，0/1，等级另记K'],
['原因 Reason','R，指出不匹配要素或业务原因','接口，0/1，排除系统错误'],
['区间 Interval','I，返回数值所在范围','接口，0/1，状态不计'],
['挂牌价 Price','price 为标准美元金额；Price 为原始元／次','正价才取 lnP，单位不明排除'],
['规模与族宽 scale, width','按 provider 或 family 计有效挂牌数取对数','国际，非负，主体缺失排除'],
['篇幅 length','标准描述字符数加一取对数','国际，非负，空文记0']
],f'国际池 {len(x)} 条，版本 {len(q)} 对，接口 {len(a)} 项。字母代码对应 api.csv 的 flags。')
desc=read('descriptives')
b['desc']=t('表 E2　主要连续与指示变量的分布','样本·变量/有效数/均值/标准差/中位数/最小/最大/缺失率',[[{'commercial':'商','H3':'价','api':'接','pairs':'对','international':'国'}[i['sample']]+'·'+i.variable,i.valid,*[f(i[k]) for k in ['mean','sd','median','min','max']],pct(i.missing)] for _,i in desc.iterrows() if i.variable in 'share trial price fexplicit fcount6 pcount6 dist same Price RawRecord Score Reason Interval BinaryResult license'.split()],f'商为商业挂牌 {b["comm"]} 条，价为美元样本 {len(j)} 条，对为 {len(q)} 对，接为 {len(a)} 项，国为 {len(x)} 条。完整分类频数见 frequencies.csv。')
b['rob1']=reg('表 F1　组合距离与同平台的交互项',[(lab,k,'same:alt' if k=='title' else 'same:dist') for lab,k in zip(['基准','逆概率','族代表','供应商内','仅标题','去第一家','去前五家'],['X','IPW','family','providerFE','title','drop1','drop5'])],'线性计数模型，供应商聚类，拟合为 R²。仅供应商内行含供应商固定效应，均不含平台固定效应。')
b['rob2']=reg('表 F2　明细系数对估计量和样本的敏感性',[(lab,k,'RawRecord') for lab,k in zip(['OLS 基准','Huber','中位数','百元以内','重叠单元','北京聚类'],['H4','Huber','Q50','cap','overlap','BJ'])],'基准及百元内用 HC3，Huber 用 H1 协方差，中位数用核密度方差。重叠行只控交易所与任务联合单元，HC3。北京行因评分被任务吸收，去掉评分项后控任务，按供应商聚类。其余控交易所及任务。依次用 R²、无、伪 R²，后三行为 R²。供方仅计已知。')
b['rob3']=reg('表 F3　按交付类型比较对数价格',[(k,'G','C(G)[T.'+k+']') for k in ['G2','G3','G4','G5','GM']],'OLS，HC3，G1 为基准，含交易所与任务固定效应，拟合为 R²，供方只计已知。GM 样本稀少，未校正的多重比较仅供探索。')
b['rob4']=reg('表 F4　同平台计数模型的集中度敏感性',[('去第一家','top1','same'),('去前五家','top5','same')],'族等权 Poisson，控制同表 6 基准，无平台固定效应，供应商聚类，拟合为偏差解释率。')
b['examples']=t('表 G1　目录短语与业务含义','原始记录/原文节选/编码与解释',[
['aws281','Trial Data from Jan 1, 2012 through 6 months ago','时间窗口，另命中匿名化'],
['aws3313','anonymized and/or aggregated','商业端也有匿名处理措辞'],
['aws462','will not be updated regularly','样本更新频率受限'],
['aws348','internal use only by the customer','仅内部使用的线索'],
['beijing111','不一致时返回，具体不一致的要素信息','G2，判断与原因'],
['beijing112','信息是否一致','G1，基本判断'],
['beijing97','案号,法院,立案时间,执行标的','G5，可复用的案件信息'],
['zhejiang69、97','unmatched｜ String｜ 不匹配的字段说明','均为 G2，不能凭名称认定字段差异'],
['zhejiang2','FinInCashScore','G4，评分'],
['beijing156','姓名、身份证号是否一致','G1，复查原遗漏'],
['zhejiang62','type｜ Number｜ 验证结果','G1，复查原遗漏'],
['beijing18','value: 在网时长区间','标题任务与响应冲突，排除']
],'来自国际描述、北京详情和浙江接口说明。标点及空白依排版规范化，样例不包含调用者个人标识。')
b['synthesis']=t('表 11　三层信息边界、实证证据、法律保护依据与治理抓手对照','信息边界/本文实证证据/对应法律与制度依据/供方与平台治理抓手',[
['披露边界（交易前）',f'试用供给呈跨族聚集（其他族免费比例每增十个百分点，匹配率增 {b["h1pp"]} 个百分点）；同平台限制声明高于跨平台但控平台后区间含零，{b["ageAuth"]} 对两端共现脱敏声明；试用与商业报价在合并及供应商内估计均含零','《反不正当竞争法》第 10 条（秘密性与合理保密措施覆盖范围）；《数据二十条》（持有与经营环节区分）','逐项列示试用版与商业版在时效、容量、更新上的差异，跨渠道绑定统一版本标识，明确共有脱敏条款不因付费而解除'],
['交付边界（履约时）',f'金融按次接口 {b["A"]} 项中，明细记录相对无明细的条件价格比 {b["h4ratio"]}（区间 {b["h4ci"]}）；同供方简详版邻近案例价差不一，浙江反例显示简详版响应均含 unmatched 字段','《著作权法》第 3、15 条（事实与汇编独创性区分）；《反不正当竞争法》第 13 条（技术管理措施与不正当获取边界）；《个保法》第 6、24 条','区分文档字段、默认返回、须另授权与可空状态，分别展示成功、查无与不一致样例，为申诉纠错保留受控解释路径'],
['使用边界（取得后）',f'{b["intl"]} 条国际有效挂牌中仅 {b["license"]} 条（0.6%）可定位明示许可，规则确认试用页仅 {b["licq"]} 对命中，模型训练用途的允许与禁止声明均为 0','《民法典》第 465、496 条（合同相对性与格式条款提示说明义务）；《数据安全法》第 21、33 条（分类分级与中介核验）','在订约前显性拆分评估、内部使用、再分发与模型训练授权，留存版本化条款快照，避免将公开目录静默推定为概括许可']
],'综合研究一、研究二与附录表 F5 整理，旨在对应实证观察与法律审查要点，不构成对个案合规的直接认定。')
text='\n\n'.join(p.read_text().strip() for p in sorted(MARKDOWN.glob('[0-9][0-9]_*.md')))+'\n'
out=re.sub(r'\{\{(\w+)\}\}',lambda m:str(b[m[1]]),text)
values_text=json.dumps({k:str(v) for k,v in b.items() if '\n' not in str(v)},ensure_ascii=False,indent=2)
if '--check' in sys.argv:
 assert (MANUSCRIPT/'paper.md').read_text()==out,'Markdown result mismatch'
 assert (RESULTS/'values.json').read_text()==values_text,'Results mapping mismatch'
 sys.exit(0)
(MANUSCRIPT / 'paper.md').write_text(out)
(RESULTS / 'values.json').write_text(values_text)
for left,right,name in [('附录 A','附录 B','A'),('附录 B','附录 C','B')]:
 (MANUSCRIPT / ('appendix'+name+'.md')).write_text(('# '+out.split('# '+left)[1].split('# '+right)[0].join([left,''])).rstrip()+'\n')
(RESEARCH / 'audit.md').write_text('# DaDaDa 原始数据与样本审计\n\n## 1　价格与记录流转\n\n'+out.split('## 4.1')[1].split('\n\n',1)[1].split('## 4.3')[0].replace('## 4.2','## 2')+'## 3　国际版本\n\n'+out.split('## 5.1')[1].split('\n\n',1)[1].split('将当前产品族')[0]+'\n\n## 4　接口筛选\n\n'+out.split('# 附录 D')[1].split('\n\n',1)[1].split('# 附录 E')[0]+'\n'+b['gtable']+'\n\n## 5　九个市场的原始行与标准化记录\n\n'+t('表 S1　平台名称及官方去重规模','文件名/原始记录/标准化/差额',[[k+'.csv',len(g),(u.market==k).sum(),len(g)-(u.market==k).sum()] for k,g in l.groupby('market')],'以 CSV 记录为单位。详细原始网址对应见 audit.csv 与 lineage.csv。'))
