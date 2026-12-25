import sys, torch, numpy as np
from PIL import Image
from spandrel import ModelLoader
m=ModelLoader().load_from_file('~/comfyui/models/upscale_models/4x_foolhardy_Remacri.pth').model.eval()
dev='mps'; m=m.to(dev).half()
def up(img, tile=256, pad=16):
    a=np.array(img.convert('RGB')).astype(np.float32)/255; H,W=a.shape[:2]; S=4
    out=np.zeros((H*S,W*S,3),np.float32)
    for y in range(0,H,tile):
        for x in range(0,W,tile):
            y0,x0=max(0,y-pad),max(0,x-pad); y1,x1=min(H,y+tile+pad),min(W,x+tile+pad)
            t=torch.from_numpy(a[y0:y1,x0:x1]).permute(2,0,1)[None].to(dev).half()
            with torch.no_grad(): o=m(t)[0].permute(1,2,0).float().cpu().numpy()
            yy,xx=(y-y0)*S,(x-x0)*S; h,w=min(tile,H-y)*S,min(tile,W-x)*S
            out[y*S:y*S+h,x*S:x*S+w]=o[yy:yy+h,xx:xx+w]
    return Image.fromarray((np.clip(out,0,1)*255+.5).astype(np.uint8))
for src,dst,size in [l.split('|') for l in sys.argv[1:]]:
    w,h=map(int,size.split('x'))
    im=Image.open(src); r=up(im).resize((w,h),Image.LANCZOS); r.save(dst); print('ok',dst,flush=True)
