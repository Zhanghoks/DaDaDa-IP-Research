from pathlib import Path
import argparse,sys,subprocess,unicodedata
import pandas as pd,pymupdf,nbformat,hashlib,re,json
from docx import Document
from paths import MANUSCRIPT, EMPIRICAL, NOTEBOOKS, RESEARCH, RESULTS, SUBMISSION, SCRIPTS, RESULT_FILES, result_file
from baseline import MANIFEST, check_digests, compare_portable, record_manifest

parser=argparse.ArgumentParser(description="Validate the research contract and an independent result baseline.")
modes=parser.add_mutually_exclusive_group()
modes.add_argument("--check-digests",action="store_true")
modes.add_argument("--refresh-baseline",action="store_true")
modes.add_argument("--reference-dir",type=Path)
parser.add_argument("--baseline",type=Path,default=MANIFEST)
parser.add_argument("--root",type=Path,default=SUBMISSION)
args=parser.parse_args()
if args.check_digests:
 check_digests(args.baseline,args.root)
 sys.exit(0)
if not args.refresh_baseline and not args.reference_dir:
 check_digests(args.baseline,args.root)

def read(n):return pd.read_csv(result_file(n),low_memory=False)
u=read('audit');x=read('international');q=read('pairs');a=read('api')
assert u.id.is_unique and x.id.is_unique and a.id.is_unique
assert len(u)==read('lineage').result.ne('official_title_provider_duplicate').sum()
assert set(u.status)=={'positive','free','negotiation','ambiguous','missing'}
assert u.loc[(u.market=='beijing')&u.raw_price.isna(),'status'].eq('missing').all()
assert not ((u.raw_pricing_type=='UPFRONT_COMMITMENT')&(u.status=='free')).any()
assert q.fid.map(x.set_index('id').family).eq(q.pid.map(x.set_index('id').family)).all()
assert q.fid.map(x.set_index('id').free).eq(1).all() and q.pid.map(x.set_index('id').free).eq(0).all()
assert q.groupby('family').weight.sum().round(8).eq(1).all()
assert q.level.eq('A').all() and q.decision.eq('confirmed_rule').all() and q.fcount6.between(0,6).all()
assert q.exclusive6.between(0,6).all()
assert x.loc[x.trial_state.eq('pending'),'trial'].isna().all()
assert set(q.pid)==set(x.loc[x.trial_state.eq('confirmed_rule'),'id'])
assert x.loc[x.h3,'fee_component_count'].eq(1).all()
assert x.loc[x.h3,'fee_type_consistent'].all() and x.loc[x.h3,'price_reconciled'].all()
assert x.loc[x.h3,'trial'].notna().all()
assert 'data_sample' not in u and 'data_sample' not in x
assert a.Price.gt(0).all() and a.G.notna().all()
screen=read('api_screen')
review=pd.read_csv(EMPIRICAL/'api_adjudication.csv',keep_default_na=False)
assert set(review.id)==set(screen.loc[~screen['filter'].isin(['非API','非正元次或缺价']),'id'])
assert set(a.id)==set(screen.loc[screen['filter'].eq('入样'),'id'])
assert a.evidence_locator.notna().all() and a.evidence_sha256.notna().all()
coeff=read('coefficients')
assert coeff.loc[coeff.model.eq('H4'),'N'].eq(len(a)).all()
assert coeff.loc[coeff.model.eq('H2'),'N'].eq(len(q)).all()
assert coeff.loc[coeff.model.eq('H3'),'N'].eq(x.h3.sum()).all()
rights=read('rights')
assert rights.groupby('right').id.nunique().eq(len(x)).all()
assert rights.groupby(['id','right']).state.nunique().eq(1).all()
assert not a.loc[a.market=='zhejiang','provider'].notna().any()
book=nbformat.read(NOTEBOOKS/'analysis.ipynb',4);nbformat.validate(book)
assert all(c.execution_count is not None and not any(out.output_type=='error' for out in c.outputs) for c in book.cells if c.cell_type=='code')
doc=Document(MANUSCRIPT/'paper.docx');pdf=pymupdf.open(MANUSCRIPT/'paper.pdf')
plain=''.join(p.get_text() for p in pdf);md=(MANUSCRIPT/'paper.md').read_text()
normalize=lambda s:re.sub(r'\s','',unicodedata.normalize('NFKC',s)).replace('−','-')
for word in ['数据交易中的信息边界设计与价值保护','参考文献']+['附录 '+k for k in 'ABCDEFGH']:
 assert normalize(word) in normalize(plain),word
for word in ['PROVISIONAL','草稿','修订稿','{{','待填写','白嫖','完整证明','精准印证']:
 assert word not in md
for v in json.load(open(RESEARCH/'crossref.json')):
 assert v['DOI'].lower() in md.lower()
for v in ['h1pp','h2fe','h3ratio','h4ratio','boot','bootmed','medci']:
 value=json.load(open(RESULTS/'values.json'))[v]
 assert normalize(value) in normalize(plain),value
count=lambda s:len(re.findall('[一-鿿]',s))
body=md.split('# 一、')[1].split('# 参考文献')[0]
main=count('\n'.join(i for i in body.splitlines() if not i.startswith(('|','注　','表 ','!['))))
append=count((MANUSCRIPT/'appendixA.md').read_text().split('\n',1)[1])
assert main>=10000 and append>=800
assert len(doc.tables)==len(re.findall('^表 [A-Z]?[0-9]+　',md,re.M))
assert len(doc.inline_shapes)==2
tex=(MANUSCRIPT/'main.tex').read_text()
assert tex.count(r'\begin{longtable}')==len(doc.tables)
assert tex.count(r'\begin{equation*}')==4
assert len(doc.element.xpath('.//m:oMathPara'))==4
assert 'XeTeX' in (pdf.metadata.get('producer') or '') or 'xdvipdfmx' in (pdf.metadata.get('producer') or '')
for heading in re.findall(r'^表 [A-Z]?[0-9]+　[^\n]+',md,re.M):
 assert normalize(heading) in normalize(plain),heading
# Every generated table data row must survive both renderers.
blocks=md.split('\n\n')
tables=[(blocks[i-1],block) for i,block in enumerate(blocks) if block.startswith('|')]
assert len(tables)==len(doc.tables)
table_normalize=lambda text:re.sub(r"(?<=[A-Za-z])-(?=[A-Za-z])","",normalize(text))
normalized_pdf=table_normalize(plain)
for (caption,block),word_table in zip(tables,doc.tables):
 rows=[[cell.strip() for cell in line.strip('|').split('|')]
       for line in block.splitlines() if not re.fullmatch(r'[| :\-]+',line)]
 word_rows=[[normalize(cell.text) for cell in row.cells] for row in word_table.rows]
 assert word_rows==[[normalize(cell) for cell in row] for row in rows],caption
 cursor=normalized_pdf.index(table_normalize(caption))
 for row in rows[1:]:
  target=table_normalize(''.join(row))
  at=normalized_pdf.find(target,cursor)
  assert at>=0,(caption,row)
  cursor=at+len(target)
subprocess.run([sys.executable,str(SCRIPTS/'render_latex.py'),'--check'],check=True)
files=sorted(RESULTS.rglob('*.csv'))
assert set(files)==set(RESULT_FILES.values())
subprocess.run([sys.executable,str(SCRIPTS/'compose.py'),'--check'],check=True)
if args.reference_dir:
 compare_portable(args.reference_dir)
elif args.refresh_baseline:
 record_manifest()
print(len(pdf),'pages',len(doc.tables),'tables',main,'body Han characters',append,'appendix A',len(files),'CSVs')
