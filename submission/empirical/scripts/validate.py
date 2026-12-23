from pathlib import Path
import pandas as pd,pymupdf,nbformat,hashlib,re,json,zipfile
from docx import Document
from paths import MANUSCRIPT, EMPIRICAL, NOTEBOOKS, RESEARCH, RESULTS, SUBMISSION, RESULT_FILES, result_file
def read(n):return pd.read_csv(result_file(n))
u=read('audit');x=read('international');q=read('pairs');a=read('api')
assert u.id.is_unique and x.id.is_unique and a.id.is_unique
assert len(u)==read('lineage').result.ne('official_title_provider_duplicate').sum()
assert set(u.status)=={'positive','free','negotiation','ambiguous','missing'}
assert u.loc[(u.market=='beijing')&u.raw_price.isna(),'status'].eq('missing').all()
assert not ((u.raw_pricing_type=='UPFRONT_COMMITMENT')&(u.status=='free')).any()
assert q.fid.map(x.set_index('id').family).eq(q.pid.map(x.set_index('id').family)).all()
assert q.fid.map(x.set_index('id').free).eq(1).all() and q.pid.map(x.set_index('id').free).eq(0).all()
assert q.groupby('family').weight.sum().round(8).eq(1).all()
assert q.level.eq('A').all() and q.fcount6.between(0,6).all()
assert a.Price.gt(0).all() and a.G.notna().all()
assert not a.loc[a.market=='zhejiang','provider'].notna().any()
book=nbformat.read(NOTEBOOKS/'analysis.ipynb',4);nbformat.validate(book)
assert all(c.execution_count is not None and not any(out.output_type=='error' for out in c.outputs) for c in book.cells if c.cell_type=='code')
doc=Document(MANUSCRIPT/'paper.docx');pdf=pymupdf.open(MANUSCRIPT/'paper.pdf')
plain=''.join(p.get_text() for p in pdf);md=(MANUSCRIPT/'paper.md').read_text()
normalize=lambda s:re.sub(r'\s','',s)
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
files=sorted(RESULTS.rglob('*.csv'))
assert set(files)==set(RESULT_FILES.values())
(EMPIRICAL/'results.sha256').write_text(''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+str(f.relative_to(SUBMISSION))+'\n' for f in files))
print(len(pdf),'pages',len(doc.tables),'tables',main,'body Han characters',append,'appendix A',len(files),'CSVs')
