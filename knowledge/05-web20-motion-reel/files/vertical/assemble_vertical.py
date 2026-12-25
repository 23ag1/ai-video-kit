from pathlib import Path
from PIL import Image,ImageDraw
import json
root=Path('~/films/showcase/render8/vert')
work=Path('~/Documents/Codex/2026-10-17/new-chat/work')
dest=work/'vertical-frames';dest.mkdir(exist_ok=True)
ranges=[('c1',0,916),('c2',917,1331),('globe',1332,1549),('c2',1550,1799),('c3',1800,2745),('c4',2746,3603),('c5',3604,5033)]
for name,start,end in ranges:
 for i in range(start,end+1):
  source=root/name/f'{i:05d}.jpg'
  if not source.is_file():raise ValueError(f'Missing frame {source}')
  with Image.open(source) as im:
   if im.size!=(1080,1920):raise ValueError(f'Wrong dimensions: {source} {im.size}')
   im.verify()
  target=dest/source.name
  if target.exists() or target.is_symlink():
   if target.resolve()!=source.resolve():raise ValueError(f'Unexpected link {target}')
  else:target.symlink_to(source)
print('Verified 5034 JPEG headers, dimensions and contiguous frames 00000–05033')
qa=work/'qa/full';qa.mkdir(exist_ok=True)
frames=list(range(0,5034,30))
for k in range(0,len(frames),30):
 sheet=Image.new('RGB',(1080,1730),'#202020');draw=ImageDraw.Draw(sheet)
 for j,f in enumerate(frames[k:k+30]):
  im=Image.open(dest/f'{f:05d}.jpg').convert('RGB');im=im.resize((180,320));x=j%6*180;y=j//6*346
  sheet.paste(im,(x,y+26));draw.text((x+5,y+7),f'{f/60:.2f}s',fill='white')
 sheet.save(qa/f'sheet-{k//30+1}.jpg',quality=90)
(work/'assembly.json').write_text(json.dumps({'frames':5034,'fps':60,'size':[1080,1920],'duration':83.9,'ranges':ranges},indent=2))
