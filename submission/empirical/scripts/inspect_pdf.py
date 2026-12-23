from pathlib import Path
from PIL import Image
import pymupdf as pdf,re
p=pdf.open('paper.pdf');print('pages',len(p))
for start in range(0,len(p),12):
 im=Image.new('RGB',(4*238,3*340),'#dedede')
 for j,page in enumerate(list(p)[start:start+12]):
  pix=page.get_pixmap(matrix=pdf.Matrix(.39,.39))
  im.paste(Image.frombytes('RGB',(pix.width,pix.height),pix.samples),(238*(j%4),340*(j//4)))
  text=page.get_text().splitlines()
  print(page.number+1,' '.join(text[1:3])[:33],' / ',' '.join(text[-5:-2])[-35:])
 im.save('/tmp/checkdd'+str(start)+'.png')
for s in [Path('paper.md').read_text().split('# 一、')[1].split('# 参考文献')[0],Path('appendixA.md').read_text()]:
 print('汉字',len(re.findall('[一-鿿]',s)))
