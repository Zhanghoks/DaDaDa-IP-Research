from pathlib import Path
import re,os,subprocess,tempfile
from copy import deepcopy
from paths import MANUSCRIPT
from docx import Document
from docx.shared import Pt,Cm,RGBColor
from docx.oxml import OxmlElement as E
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH as Al
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
d=Document();sec=d.sections[0];sec.page_height=Cm(29.7);sec.page_width=Cm(21)
sec.left_margin=sec.right_margin=Cm(2.35);sec.top_margin=Cm(2.3);sec.bottom_margin=Cm(2.2)
sec.header_distance=Cm(1.1);sec.footer_distance=Cm(1.05)
d.core_properties.title='数据交易中的信息边界设计与价值保护';d.core_properties.author=''
ink='15364C';teal='126862';gray='425A65'
def node(n,**a):
 e=E('w:'+n)
 for k,v in a.items():e.set(qn('w:'+k),str(v))
 return e
def font(r,size,color='172C36',bold=False,sans=False):
 r.font.name='Times New Roman';r.font.size=Pt(size);r.font.color.rgb=RGBColor.from_string(color);r.bold=bold
 r._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),('PingFang SC' if sans else 'Songti SC') if os.uname().sysname=='Darwin' else ('Noto Sans CJK SC' if sans else 'Noto Serif CJK SC'))
 return r
def fmt(p,line=19,before=0,after=4,keep=False,align=Al.LEFT):
 p.alignment=align;pf=p.paragraph_format;pf.line_spacing=Pt(line);pf.space_before=Pt(before);pf.space_after=Pt(after);pf.keep_with_next=keep;pf.widow_control=True
 return p
def line(text,size=11,color=ink,bold=False,sans=True,style=None,**kwargs):
 p=fmt(d.add_paragraph(style=style),**kwargs);font(p.add_run(text),size,color,bold,sans);return p
font(fmt(sec.header.paragraphs[0],14).add_run('知识产权课程论文     /     数据交易与创新治理                                            DaDaDa    ·    跨平台实证研究'),9,gray,False,True)
p=fmt(sec.footer.paragraphs[0],14,align=Al.CENTER);font(p.add_run('—   '),9,gray);p._p.append(node('fldSimple',instr='PAGE'));font(p.add_run('   —'),9,gray)
blocks=(MANUSCRIPT / 'paper.md').read_text().strip().split('\n\n');refs=False
for i,bl in enumerate(blocks):
 b=bl.strip()
 if i==0:line(b[2:],21,ink,True,style=None,line=34,before=14,after=2,align=Al.CENTER,keep=True)
 elif i==1:line('——'+b[3:],14,teal,True,line=25,align=Al.CENTER,keep=True)
 elif i==2:line(b,10,gray,False,False,line=16,after=14,align=Al.CENTER,keep=True)
 elif b.startswith('# '):
  refs=b=='# 参考文献'
  p=line(b[2:],15,ink,True,style='Heading 1',line=24,before=10,after=6,keep=True)
  if b.startswith(('# 附录 A','# 附录 H')):p.paragraph_format.page_break_before=True
 elif b.startswith('## '):line(b[3:],12,teal,True,style='Heading 2',line=21,before=7,after=4,keep=True)
 elif b.startswith('$$') and b.endswith('$$'):
  # Pandoc translates the same Markdown math to editable Word math.
  equation= re.sub(r'\\tag\*?\{(H[1-4])\}', '', b)
  tag=re.search(r'\\tag\*?\{(H[1-4])\}', b)
  with tempfile.TemporaryDirectory() as tmp:
   target=Path(tmp)/'equation.docx'
   subprocess.run(['pandoc','-f','markdown','-t','docx','-o',str(target)],input=equation.encode(),check=True)
   converted=Document(target)
   math_paragraphs=[paragraph for paragraph in converted.paragraphs if paragraph._p.xpath('.//m:oMathPara | .//m:oMath')]
   assert math_paragraphs, 'Pandoc did not produce native equation'
   for paragraph in math_paragraphs:
    new_paragraph=fmt(d.add_paragraph(),18,4,4,False,Al.CENTER)
    if tag:font(new_paragraph.add_run(tag[1]+'  '),10,ink)
    for math in paragraph._p.xpath('./m:oMathPara | ./m:oMath'):
     new_paragraph._p.append(deepcopy(math))
 elif b.startswith('!['):
  cap,img=re.match(r'!\[(.*)\]\((.*)\)',b).groups();p=d.add_paragraph();p.alignment=Al.CENTER;p.paragraph_format.keep_with_next=True;p.paragraph_format.space_after=Pt(0)
  p.add_run().add_picture(str(MANUSCRIPT / img),width=Cm(15.1));line(cap,10.5,ink,True,line=16,keep=True,align=Al.CENTER)
 elif re.match(r'表 [A-Z]?\d+　',b):
  title=b;line(b,10.5,ink,True,line=17,before=5,after=4,keep=True,align=Al.CENTER)
 elif b.startswith('|'):
  rows=[[x.strip() for x in l.strip('|').split('|')] for l in b.splitlines() if '---' not in l]
  nc=len(rows[0]);tb=d.add_table(rows=len(rows),cols=nc);tb.autofit=False
  weights={3:[29,36,35],4:[14,45,17,24],5:[24,19,19,19,19],6:[25,15,15,15,15,15],7:[23,16,14,12,12,11,12],8:[20,12,12,12,11,10,11,12]}[nc]
  if title.startswith('表 E2'):weights=[21,10,12,12,11,9,15,10]
  if title.startswith('表 D') and nc==5:weights=[15,15,25,30,15]
  if title.startswith('表 G'):weights=[21,43,36]
  if title.startswith('表 E1'):weights=[32,39,29]
  for col,w in zip(tb.columns,weights):col.width=Cm(16.3*w/100)
  for j,(row,vs) in enumerate(zip(tb.rows,rows)):
   tr=row._tr.get_or_add_trPr();tr.append(node('cantSplit'))
   if j==0:tr.append(node('tblHeader'))
   for k,(cell,val,w) in enumerate(zip(row.cells,vs,weights)):
    cell.width=Cm(16.3*w/100);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
    tc=cell._tc.get_or_add_tcPr();tc.append(node('shd',fill=ink if j==0 else 'EAF1F2' if j%2 else 'F8FAFB'))
    al=Al.LEFT if k==0 or nc==3 or (nc==4 and k==1) else Al.CENTER
    p=fmt(cell.paragraphs[0],12 if title.startswith('表 E') else 13,1 if title.startswith('表 E') else 2,1 if title.startswith('表 E') else 2,len(rows)<13 or j==0 or j==len(rows)-1,al)
    font(p.add_run(val),8.7 if nc==8 else 9.2,'FFFFFF' if j==0 else ink,j==0,True)
 elif b.startswith('注　'):line(b,9,gray,False,True,line=14,before=3,after=6).paragraph_format.keep_together=True
 elif refs:
  p=fmt(d.add_paragraph(),15,0,5);p.paragraph_format.left_indent=Pt(18);p.paragraph_format.first_line_indent=Pt(-18);p.paragraph_format.keep_together=True
  for j,v in enumerate(b.split('*')):font(p.add_run(v),10).italic=bool(j%2)
 else:
  special=b.startswith(('摘要','关键词'))
  p=fmt(d.add_paragraph(),18 if special else 20,0,6,False,Al.JUSTIFY)
  if special:font(p.add_run(b.split('　')[0]+'　'),10.5,teal,True,True);b=b.split('　',1)[1]
  else:p.paragraph_format.first_line_indent=Pt(22)
  for j,v in enumerate(b.split('**')):font(p.add_run(v),10.5 if special else 11,ink if j%2 else '17252B',bool(j%2))
d.save(MANUSCRIPT / 'paper.docx')
