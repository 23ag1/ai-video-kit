import numpy as np, sys, json, cv2
from PIL import Image
import scipy.ndimage as nd
from skimage.morphology import skeletonize
S=0.5
P=dict(th=100, prune=18, mincomp=160, bridge=34, minA=2500)
for kv in sys.argv[1:]:
    k,v=kv.split('='); P[k]=float(v)
im=Image.open('~/films/showcase/assets/wikiglobe/owner_ref_globe.png').convert('RGBA')
W0,H0=im.size; W,H=int(W0*S),int(H0*S)
a=np.array(im.resize((W,H),Image.LANCZOS)).astype(np.float32)
CX,CY,R=1917.09*S,890.66*S,898.22*S
yy,xx=np.mgrid[0:H,0:W]; rr=np.hypot(xx-CX,yy-CY)/R
alpha=a[...,3]; rgb=a[...,:3]; lum=rgb.mean(2); mx=rgb.max(2); mn=rgb.min(2); sat=(mx-mn)/(mx+1)
ing=(rr<0.993)&(alpha>40)&(yy<1695*S)
dark=ing&(lum<P['th'])&(sat<0.45)
dark=nd.binary_closing(dark,iterations=1)
sk=skeletonize(dark)
def nbrs(m):
    k=np.ones((3,3)); k[1,1]=0; return nd.convolve(m.astype(np.uint8),k,mode='constant')
# prune spurs: remove endpoints N times, then regrow from remaining endpoints within the original skeleton
orig=sk.copy(); cur=sk.copy()
N=int(P['prune'])
for i in range(N):
    e=cur&(nbrs(cur)<=1); cur=cur&~e
# regrow
for i in range(N):
    e=cur&(nbrs(cur)<=1)
    grow=nd.binary_dilation(e,structure=np.ones((3,3)))&orig&~cur
    cur=cur|grow
# drop small components
lab,n=nd.label(cur,structure=np.ones((3,3)))
sz=nd.sum(np.ones_like(lab),lab,index=np.arange(1,n+1))
cur=np.isin(lab,np.nonzero(sz>=P['mincomp'])[0]+1)
# bridge endpoints to nearest other skeleton pixel within distance
lab,n=nd.label(cur,structure=np.ones((3,3)))
ends=np.argwhere(cur&(nbrs(cur)==1))
pts=np.argwhere(cur)
out=cur.astype(np.uint8).copy()
from scipy.spatial import cKDTree
T=cKDTree(pts)
B=P['bridge']
for (y,x) in ends:
    # direction of the branch near the end: walk back few pixels
    idx=T.query_ball_point((y,x),B)
    best=None;bd=1e9
    for j in idx:
        py,px=pts[j]
        d=np.hypot(py-y,px-x)
        if d<6: continue
        # exclude pixels belonging to the same local branch (geodesically close): use component + local window check
        if lab[py,px]==lab[y,x] and d<B*0.6:
            # same component: only accept if far along the skeleton; approximate by requiring d>12 and not in the 15px local neighbourhood chain
            continue
        if d<bd: bd=d;best=(py,px)
    if best is not None:
        cv2.line(out,(int(x),int(y)),(int(best[1]),int(best[0])),1,1)
# also the globe limb acts as a boundary
seam=nd.binary_dilation(out>0,iterations=2)
reg,n=nd.label(ing&~seam)
areas=nd.sum(np.ones_like(reg),reg,index=np.arange(1,n+1))
keep=np.nonzero(areas>P['minA'])[0]+1
km=np.isin(reg,keep)
dist,(iy,ix)=nd.distance_transform_edt(~km,return_indices=True)
full=reg[iy,ix]; full[~ing]=0
ids=np.unique(full[full>0]); remap=np.zeros(full.max()+1,np.int32); remap[ids]=np.arange(1,len(ids)+1); full=remap[full]
np.save('lab2.npy',full)
rng=np.random.default_rng(5); col=rng.integers(40,255,(full.max()+1,3)); col[0]=0
vis=(col[full]*0.55+rgb*0.45)
vis[out>0]=[255,0,0]
Image.fromarray(vis.astype(np.uint8)).crop((480,40,1440,900)).save('seg2.png')
print('pieces',full.max(), 'areas', sorted([int(x) for x in nd.sum(np.ones_like(full),full,index=np.arange(1,full.max()+1))])[::4])
# ---- export for the engine
import os
OUT='~/films/showcase/assets/wikiglobe/v8'; os.makedirs(OUT,exist_ok=True)
base=np.array(im.resize((W,H),Image.LANCZOS)).astype(np.uint8)
cut=int(1695*S)
inG=(rr<1.0)
for y in range(cut,H):
    sy=2*cut-y
    if sy<0: break
    row=inG[y]
    base[y,row]=base[sy,row]
base[~inG]=0
# soft limb alpha
edge=np.clip((1.0-rr)*R/1.5,0,1)
base[...,3]=(np.minimum(base[...,3].astype(np.float32)/255, edge)*255).astype(np.uint8)
base[~inG,3]=0
# labels: fill whole disk (incl. the inpainted bottom) with nearest label
lab=full.copy(); disk=inG&(base[...,3]>10)
km=lab>0
dist,(iy,ix)=nd.distance_transform_edt(~km,return_indices=True)
lab=lab[iy,ix]; lab[~disk]=0
Image.fromarray(base).save(f'{OUT}/base.png')
L=np.zeros((H,W,4),np.uint8); L[...,0]=lab; L[...,3]=255
Image.fromarray(L).save(f'{OUT}/labels.png')
pcs=[]
for i in range(1,lab.max()+1):
    ys,xs=np.nonzero(lab==i)
    if len(ys)==0: continue
    pcs.append(dict(id=int(i),cx=float(xs.mean()),cy=float(ys.mean()),x0=int(xs.min()),y0=int(ys.min()),x1=int(xs.max())+1,y1=int(ys.max())+1,area=int(len(ys))))
json.dump(dict(W=W,H=H,CX=CX,CY=CY,R=R,pieces=pcs),open(f'{OUT}/pieces.json','w'))
print('exported',len(pcs))
