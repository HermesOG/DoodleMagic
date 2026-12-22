import numpy as np, os
from PIL import Image
from scipy import ndimage as ndi
H=os.path.dirname(os.path.abspath(__file__)); z=np.load(H+'/lm_raw.npz'); a=z['a'].astype(np.float32); b=z['b'].astype(np.float32)
def den(x):
    m=ndi.median_filter(x,3); return .5*m+.5*ndi.gaussian_filter(m,.8)
R=den(a[...,0]); G=den(a[...,1]); B=den(b); print(np.percentile(R,[50,95,99]),np.percentile(G,[50,95,99]),np.percentile(B,[50,95,99]))
o=np.stack([np.clip(R,0,1)**.5,np.clip(G/2.5,0,1)**.5,np.clip(B/.5,0,1)**.5],-1)
Image.fromarray((o*255+.5).astype(np.uint8)).save(H+'/../../apps/client/public/tex/lightmap.webp',quality=92,method=5)
