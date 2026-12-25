import sys,os
from PIL import Image
st=sys.argv[1]; w=int(sys.argv[2]) if len(sys.argv)>2 else 275
d=os.path.expanduser("~/Desktop/cartoon-pipeline/styles/%s/frames/"%st)
ims=[Image.open(d+t+".png").convert("RGB") for t in ("a_trio","b_grandpa","c_neighbor","d_kid") if os.path.exists(d+t+".png")]
h=int(ims[0].height*w/ims[0].width)
m=Image.new("RGB",(w*len(ims),h))
for i,im in enumerate(ims): m.paste(im.resize((w,h),Image.LANCZOS),(i*w,0))
o=os.path.expanduser("~/Desktop/cartoon-pipeline/styles/%s/_mont.jpg"%st); m.save(o,quality=88); print(o,m.size)
