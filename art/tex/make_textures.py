"""Тайловые текстуры Регистана: альбедо + нормаль + (AO, шероховатость, металл). Всё считается формулами."""
import numpy as np, sys, os
from PIL import Image
from scipy import ndimage as ndi
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../apps/client/public/tex')
S=2048; F=1024
def hexc(h): h=h.lstrip('#'); return np.array([int(h[i:i+2],16)/255 for i in (0,2,4)])
def grid(n=S): 
    a=(np.arange(n)+.5)/n; return np.meshgrid(a,a)
def noise(seed,beta=2.0,n=S,lo=1,hi=1e9,sx=1,sy=1):
    r=np.random.default_rng(seed); f=np.fft.rfft2(r.standard_normal((n,n)))
    ky=np.fft.fftfreq(n)*n; kx=np.fft.rfftfreq(n)*n; k=np.hypot(kx[None]*sx,ky[:,None]*sy); k[0,0]=1
    a=k**(-beta/2); a[(k<lo)|(k>hi)]=0; a[0,0]=0
    v=np.fft.irfft2(f*a,s=(n,n)); return v/v.std()
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def mix(a,b,t): return a*(1-t[...,None])+b*t[...,None]
def frac(x): return x-np.floor(x)
def hash2(i,j,s=0):
    v=np.sin(i*127.1+j*311.7+s*74.7)*43758.5453; return v-np.floor(v)
def save(name,alb,h,rough,metal=None,size=F,strength=1.0,world=1.0,blur_ao=14):
    n=h.shape[0]
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*.5*n/world*strength; dy=(np.roll(h,-1,0)-np.roll(h,1,0))*.5*n/world*strength
    N=np.stack([-dx,dy,np.ones_like(dx)],-1); N/=np.linalg.norm(N,axis=-1,keepdims=True)
    ao=np.clip(1-(ndi.gaussian_filter(h,blur_ao,mode='wrap')-h)*8/world*2,0,1) if world else np.ones_like(h)
    m=np.zeros_like(h) if metal is None else metal
    rm=np.stack([ao,rough,m],-1)
    for suf,im,q in (('a',alb,86),('n',N*.5+.5,90),('r',rm,82)):
        img=Image.fromarray((np.clip(im,0,1)*255+.5).astype(np.uint8)).resize((size,size),Image.LANCZOS)
        img.save(f'{OUT}/{name}_{suf}.webp',quality=q,method=5)
    print(name,'ok',flush=True)
W=hexc
def brick_base(rows,cols,seed,X,Y,mort=.09,stagger=.5):
    r=np.floor(Y*rows); fy=frac(Y*rows); x=X*cols+(r%2)*stagger; c=np.floor(x)%cols; fx=frac(x)
    ax=1/cols; ay=1/rows
    d=np.minimum(np.minimum(fx,1-fx)*ax,np.minimum(fy,1-fy)*ay)*rows
    return r,c,fx,fy,d
def t_brick():
    X,Y=grid(); w=noise(3,2.2)*.0012
    r,c,fx,fy,d=brick_base(30,8,1,X+w,Y+np.roll(w,300,0))
    v=hash2(r,c); v2=hash2(r,c,5)
    pal=[W('#c59a66'),W('#b5824f'),W('#d8b27c'),W('#a87347')]
    alb=np.zeros(X.shape+(3,))
    for i,p in enumerate(pal): alb+=p*((v*4).astype(int)==i)[...,None]
    fine=noise(5,1.2,lo=20); big=noise(6,2.6,hi=12)
    alb*=(1+.05*fine+.05*big+.12*(v2-.5))[...,None]
    chip=ss(.9,1.7,noise(8,1.9,lo=6)); m=ss(.05,.13,d-chip*.05)
    alb=mix(W('#8d7355')*(1+.08*fine)[...,None],alb,m)
    h=(m*.006+fine*.0005+ (v2-.5)*.002 -chip*.0015*m)
    save('brick',alb,h,np.clip(.86+.05*fine,0,1),world=2.0,strength=1.6)
def t_bannai():
    X,Y=grid(); N=32
    i=np.floor(X*N); j=np.floor(Y*N); fx=frac(X*N); fy=frac(Y*N); d=np.minimum(np.minimum(fx,1-fx),np.minimum(fy,1-fy))
    a=(i+j)%16; b=(i-j)%16
    def dd(v,k): return np.minimum((v-k)%16,(k-v)%16)
    la=np.minimum(dd(a,0),1e9); lb=dd(b,0)
    line=(np.minimum(la,lb)==0); line2=(np.minimum(la,lb)==1)
    # ромбы: центр
    u=((i+j)%16-8); v=((i-j)%16-8); cen=(np.maximum(abs(u),abs(v))<=2); ring=(np.maximum(abs(u),abs(v))==4)
    k=hash2(i,j); fine=noise(11,1.2,lo=20)
    ochre=mix(W('#c79c69')[None,None]*np.ones(X.shape+(3,)),W('#ad7d4d')[None,None],k)
    turq=mix(W('#1fb3ae')*np.ones(X.shape+(3,)),W('#0f8f9c')[None,None],k)
    cob=mix(W('#1d3f9e')*np.ones(X.shape+(3,)),W('#142c78')[None,None],k)
    whi=W('#e9e2cf')*np.ones(X.shape+(3,))
    alb=ochre.copy(); g=np.zeros(X.shape)
    for mask,col in ((line,cob),(line2&~line,turq),(ring,turq),(cen,cob),((u==0)&(v==0),whi)):
        alb=np.where(mask[...,None],col,alb); g=np.where(mask,1,g)
    m=ss(.03,.1,d); alb*=(1+.05*fine)[...,None]; alb=mix(W('#94795a')*np.ones(X.shape+(3,)),alb,m)
    h=m*.005+g*.002+(k-.5)*.0016+fine*.0004*(1-g)
    save('bannai',alb,h,np.where(g>0,.22+.1*k,.86)*m+.9*(1-m),world=2.0,strength=1.5)
def star8(x,y,s): return np.minimum(np.maximum(abs(x),abs(y))-s,(abs(x)+abs(y))/np.sqrt(2)-s)
def petals(x,y,n,r0,amp,ph=0):
    r=np.hypot(x,y); t=np.arctan2(y,x); return r-r0*(1-amp+amp*np.abs(np.cos(t*n/2+ph))**.6)
def lay(alb,mask,col): return alb*(1-mask[...,None])+col*mask[...,None]
def t_girih():
    X,Y=grid(); aa=1.6/S
    def fil(d): return ss(aa,-aa,d)
    n1=noise(21,2.4,hi=30); fine=noise(22,1.0,lo=60)
    cx=X-.5; cy=Y-.5; kx=frac(X)-(X>.5); ky=frac(Y)-(Y>.5)
    s=.3536; d=star8(cx,cy,s)
    alb=np.ones(X.shape+(3,))*W('#16317f')           # крест: кобальт
    alb=lay(alb,fil(petals(kx,ky,4,.30,.75)),W('#1b8f9f')); alb=lay(alb,fil(petals(kx,ky,4,.23,.7)),W('#0f2464'))
    alb=lay(alb,fil(petals(kx,ky,8,.13,.5)),W('#efe6cf')); alb=lay(alb,fil(petals(kx,ky,8,.085,.5)),W('#c98a2b')); alb=lay(alb,fil(np.hypot(kx,ky)-.022),W('#16317f'))
    for sx,sy in ((.5,.18),(.5,.82),(.18,.5),(.82,.5)):
        pass
    alb=lay(alb,fil(d),W('#19a7a6'))                  # звезда: бирюза
    alb=lay(alb,fil(star8(cx,cy,s*.80)),W('#f0e8d4')); alb=lay(alb,fil(star8(cx,cy,s*.755)),W('#14307c'))
    alb=lay(alb,fil(petals(cx,cy,8,.225,.62)),W('#23b7b0')); alb=lay(alb,fil(petals(cx,cy,8,.17,.55)),W('#f0e8d4'))
    alb=lay(alb,fil(petals(cx,cy,8,.135,.5,np.pi/2)),W('#c98a2b')); alb=lay(alb,fil(petals(cx,cy,8,.075,.4)),W('#14307c')); alb=lay(alb,fil(np.hypot(cx,cy)-.03),W('#f0e8d4'))
    line=fil(abs(d)-.013); alb=lay(alb,line,W('#f3ead3'))
    crack=ss(.985,1.0,1-abs(noise(23,1.9,lo=4,hi=200))*.12)*0
    tile=np.minimum(np.minimum(frac(X*4),1-frac(X*4)),np.minimum(frac(Y*4),1-frac(Y*4)))/4
    j=ss(.0,.0035,tile); alb*=(1+.05*n1+.02*fine)[...,None]; alb=mix(W('#6b6254')*np.ones(X.shape+(3,)),alb,j)
    h=j*.003+line*.0022+n1*.0005
    save('girih',alb,h,np.clip(.2+.05*n1+(1-j)*.6,0.08,1),world=1.0,strength=1.3)
def t_band():
    X,Y=grid(); aa=1.6/S; fil=lambda d: ss(aa,-aa,d); n1=noise(31,2.4,hi=30)
    alb=np.ones(X.shape+(3,))*W('#142b74'); y=Y-.5
    h=np.zeros(X.shape)
    # плетёнка из двух лент
    for ph,col in ((0,'#efe6cf'),(np.pi,'#1fb0ab')):
        w=.17*np.sin(2*np.pi*X*2+ph)+.03*np.sin(6*np.pi*X*2+ph); slope=np.sqrt(1+(2*np.pi*2*.17*np.cos(2*np.pi*X*2+ph))**2)
        d=abs(y-w)/slope-.028; m=fil(d); over=(np.cos(2*np.pi*X*2+ph)>0) if ph else np.ones(X.shape,bool)
        edge=fil(abs(d)-.006); alb=lay(alb,fil(d-.012)*over,W('#0d1c50')); alb=lay(alb,m*over,W(col)); h=np.maximum(h,m*.003)
    for k in range(2):
        for c0 in (.0,.25,.5,.75):
            dx=(X-c0-(.125 if k else 0)+.5)%1-.5
            q=petals(dx,y-(0 if k else 0),8,.05 if k else .075,.5); 
            if k==0: 
                alb=lay(alb,fil(petals(dx,y-.0,8,.0,.5)),W('#c98a2b'))
            else: alb=lay(alb,fil(q),W('#d59a35')); alb=lay(alb,fil(np.hypot(dx,y)-.018),W('#142b74'))
    for s0,w,col in ((.36,.012,'#efe6cf'),(.40,.03,'#17a2a4'),(.445,.012,'#c98a2b'),(.48,.03,'#efe6cf')):
        m=fil(abs(abs(y)-s0)-w); alb=lay(alb,m,W(col)); h=np.maximum(h,m*.002)
    tri=abs(frac(X*16)-.5)/16*2; m=fil(.0-(tri*.5-abs(abs(y)-.40)*.6-.004)); 
    alb=lay(alb,fil(abs(abs(y)-.40)+abs((X*12)%1-.5)/12*1.4-.024),W('#142b74'))
    alb*=(1+.05*n1)[...,None]
    save('band',alb,h+n1*.0004,np.clip(.2+.04*n1,0,1),world=1.0,strength=1.3)
def t_dome():
    X,Y=grid(); N=24; i=np.floor(X*N); j=np.floor(Y*N*2); o=(j%2)*.5; fx=frac(X*N+o); i=np.floor(X*N+o)%N; fy=frac(Y*N*2)
    d=np.minimum(np.minimum(fx,1-fx),np.minimum(fy,1-fy)*.5); k=hash2(i,j); n1=noise(41,2.4,hi=24); fine=noise(42,1.1,lo=30)
    alb=mix(W('#1bb5ae')*np.ones(X.shape+(3,)),W('#0c8a99')[None,None],np.clip(k*.8+.18*n1,0,1))
    dark=(hash2(i,j,9)>.93); alb=np.where(dark[...,None],W('#1b4fa0'),alb); alb=np.where((hash2(i,j,4)>.985)[...,None],W('#b99a6b'),alb)
    m=ss(.03,.1,d); alb*=(1+.03*fine)[...,None]; alb=mix(W('#5e6b62')*np.ones(X.shape+(3,)),alb,m)
    save('dome',alb,m*.003+(k-.5)*.0015+n1*.0004,np.clip(.17+.12*k+(1-m)*.6,0,1),world=1.0,strength=1.2)
def t_floor():
    X,Y=grid(); w=noise(51,2.3)*.0015; Xw=X+w; Yw=Y+np.roll(w,500,1)
    # плиты 1 м с вставками-ромбами на углах
    N=4; i=np.floor(Xw*N)%N; j=np.floor(Yw*N)%N; fx=frac(Xw*N)-.5; fy=frac(Yw*N)-.5
    cor=(.5-abs(fx))+(.5-abs(fy)); dia=cor-.17; edge=np.minimum(.5-abs(fx),.5-abs(fy))
    k=hash2(i,j); fine=noise(52,1.2,lo=16); big=noise(53,2.6,hi=10); mid=noise(54,2.0,lo=8,hi=80)
    st=mix(W('#b9a385')*np.ones(X.shape+(3,)),W('#a08a6e')[None,None],np.clip(k*.7+.2*big+.15,0,1))*(1+.045*fine+.05*mid)[...,None]
    ii=np.round(Xw*N)%N; jj=np.round(Yw*N)%N; tq=np.where(((ii+jj)%2==0)[...,None],W('#1a8f97'),W('#1c3f8d'))*(1+.05*mid)[...,None]
    isd=dia<0; alb=np.where(isd[...,None],tq,st)
    g=np.minimum(edge+(isd)*9,abs(dia)/1.414); m=ss(.006,.022,g-.006*np.clip(mid,0,2))
    crack=1-ss(.0,.035,abs(noise(55,2.1,lo=3,hi=120))); crack*=ss(.9,1.6,noise(56,2.4,lo=2,hi=8))
    alb=mix(W('#5d5243')*np.ones(X.shape+(3,)),alb,m*(1-.75*crack))
    h=m*.007+(k-.5)*.005*(~isd)+mid*.0009+fine*.0003-crack*.004
    save('floor',alb,h,np.clip(np.where(isd,.3,.66)+.07*mid+.2*(1-m),.1,1),world=4.0,strength=1.8)
def t_rock():
    X,Y=grid(); a=noise(61,2.3,sy=.45); b=noise(62,1.8,lo=6,sy=.5); c=noise(63,1.2,lo=30)
    h=-abs(a)*.12+-abs(b)*.05+c*.006; hn=(h-h.min())/(h.max()-h.min())
    alb=mix(W('#4c4540')*np.ones(X.shape+(3,)),W('#a08d78')[None,None],np.clip(hn*1.25-.15+.05*c,0,1))
    moss=ss(.8,1.8,noise(65,2.6,hi=20)); alb=mix(alb,W('#6f7a58')*np.ones(X.shape+(3,)),moss*.35)
    save('rock',alb,h,np.clip(.88+.04*c,0,1),world=4.0,strength=1.3,blur_ao=24)
def t_ground():
    X,Y=grid(); a=noise(71,2.4); b=noise(72,1.4,lo=12); c=noise(73,1.0,lo=60)
    alb=mix(W('#3f4a35')*np.ones(X.shape+(3,)),W('#6b6a45')[None,None],np.clip(.5+.25*a,0,1)); alb=mix(alb,W('#7a6348')*np.ones(X.shape+(3,)),ss(.6,1.6,b)*.7)
    alb*=(1+.09*c+.06*b)[...,None]; save('ground',alb,b*.012+c*.004,np.clip(.93+.02*b,0,1),world=4.0,strength=1.0)
def t_wood():
    X,Y=grid(); g=noise(81,1.7,lo=2,sy=.06); k=np.floor(X*4); v=hash2(k,0); f=frac(X*4); aa=1.6/S; fil=lambda d: ss(aa,-aa,d)
    alb=mix(W('#5a3a22')*np.ones(X.shape+(3,)),W('#8a5c35')[None,None],np.clip(.5+.22*g+.3*(v-.5),0,1))
    cx=X-.5; cy=frac(Y)-.5; d=star8(cx,cy,.3536); kx=X-(X>.5); ky=Y-(Y>.5); q=np.minimum(abs(d)-.018,np.minimum(abs(petals(cx,cy,8,.2,.6))-.012,abs(petals(kx,ky,8,.2,.6))-.012))
    car=fil(q); alb=alb*(1-.55*car[...,None]); save('wood',alb,g*.0008-car*.012,np.clip(.62+.06*g,0,1),world=1.0,strength=1.0)
def t_medal():
    """Розетка в центре площади: 12 м, не тайлится. Солнце с лучами и гирихом."""
    n=S; a=(np.arange(n)+.5)/n*2-1; X,Y=np.meshgrid(a,a); r=np.hypot(X,Y); t=np.arctan2(Y,X); aa=3/n; fil=lambda d: ss(aa,-aa,d)
    n1=noise(91,2.4,hi=30); mid=noise(92,1.9,lo=8,hi=100); fine=noise(93,1.1,lo=40)
    stone=mix(W('#bda888')*np.ones(X.shape+(3,)),W('#a48d70')[None,None],np.clip(.5+.3*n1,0,1)); alb=stone.copy(); gl=np.zeros(X.shape); h=np.zeros(X.shape)
    def L(m,c,gz=1,hh=.0):
        nonlocal alb,gl,h; alb=lay(alb,m,W(c)); gl=gl*(1-m)+gz*m; h=np.maximum(h,m*hh)
    def pstar(nf,R,rin,ph=0):
        s=np.pi/nf; q=np.abs(((t+ph+s)%(2*s))-s); x=r*np.cos(q); y=r*np.sin(q); ax,ay=R,0; bx,by=rin*np.cos(s),rin*np.sin(s)
        nx,ny=(by-ay),-(bx-ax); L_=np.hypot(nx,ny); return ((x-ax)*nx+(y-ay)*ny)/L_
    L(fil(r-.985),'#142b74'); L(fil(r-.965),'#efe6cf'); L(fil(r-.95),'#17999f')
    k=np.abs(((t*24/np.pi)%2)-1); L(fil(np.abs(r-.90)+k*.035-.035),'#142b74'); L(fil(r-.852),'#efe6cf'); L(fil(r-.838),'#142b74')
    L(fil(pstar(16,.83,.60)),'#17a0a2'); L(fil(pstar(16,.80,.575)),'#efe6cf'); L(fil(pstar(16,.785,.562)),'#0f2567')
    L(fil(pstar(16,.70,.45,np.pi/16)),'#c98a2b'); L(fil(pstar(16,.685,.44,np.pi/16)),'#17a0a2'); 
    for i in range(16):
        an=i*np.pi/8; px=X-np.cos(an)*.69; py=Y-np.sin(an)*.69; L(fil(np.hypot(px,py)-.028),'#efe6cf'); L(fil(np.hypot(px,py)-.017),'#c98a2b')
    L(fil(pstar(8,.60,.42)),'#efe6cf'); L(fil(pstar(8,.585,.408)),'#142b74'); L(fil(pstar(8,.50,.33,np.pi/8)),'#17a0a2')
    L(fil(r-.36),'#efe6cf'); L(fil(r-.345),'#0f2567')
    L(fil(pstar(32,.335,.24)),'#d79a33',1,.002); L(fil(pstar(32,.30,.215,np.pi/32)),'#f0c566',1,.002); L(fil(r-.20),'#d79a33',1,.003); L(fil(r-.185),'#0b1433'); 
    L(fil(r-.17),'#f0c566',1,.003); L(fil(np.hypot(X-.0,Y)-.13),'#0b1433')
    wear=ss(.7,1.5,noise(95,2.2,lo=2,hi=60)+.25*mid)*ss(.15,.5,r); alb=mix(alb,stone*.92,wear*.85); gl*=1-wear
    crack=(1-ss(0,.03,abs(noise(96,2.1,lo=3,hi=90))))*ss(.4,1.2,noise(97,2.4,lo=2,hi=8)); alb*=(1-.6*crack)[...,None]*(1+.04*fine+.04*mid)[...,None]
    metal=np.zeros(X.shape); gold=(fil(r-.335)*(1-fil(r-.185))+fil(r-.17)*(1-fil(r-.13)))*gl; metal=np.clip(gold,0,1)*.0
    save('medal',alb,h*3+mid*.002-crack*.01-wear*.006,np.clip(.68-.42*gl+.06*mid,.1,1),metal,size=2048,world=12.0,strength=2.0)
ALL=dict(brick=t_brick,bannai=t_bannai,girih=t_girih,band=t_band,dome=t_dome,floor=t_floor,rock=t_rock,ground=t_ground,wood=t_wood,medal=t_medal)
if __name__=='__main__':
    for n in (sys.argv[1:] or ALL): ALL[n]()
