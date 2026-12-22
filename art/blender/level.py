import bpy, sys, os, math, random, json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
HERE=os.path.dirname(os.path.abspath(__file__)); PUB=os.path.join(HERE,'../../apps/client/public/models')
random.seed(7); info=dict(lanterns=[],trees=[],pads=[],spawns=[],starts=[],braziers=[],floaters=[])
K=Kit()
def world(k,p): q=k.T@V(p); return [round(q.x,3),round(q.z,3),round(-q.y,3)]   # -> координаты three.js
def jagf(seed,lo,hi,start,end,step=9):
    def f(ph):
        t=(ph-start)/(end-start); 
        if t<=0 or t>=1: return 1
        i=math.floor(t*step); return lo+(hi-lo)*(N.noise(V((i*1.7+seed,seed*2.1,0)))*.5+.5)
    return f
# ---------- повторяемые части
def finial(k,z,s=1):
    k.lathe([(0.09*s,z),(.3*s,z+.35*s),(.09*s,z+.7*s),(.22*s,z+.95*s),(.07*s,z+1.2*s),(.14*s,z+1.4*s),(.04*s,z+1.6*s),(0,z+2.6*s)],'gold',10)
def dome(k,r,z,h,ribs=40,seg=None,amp=.07,jag=None):
    P=[]; n=18
    for i in range(n+1):
        t=i/n; a=t*PI/2
        rr=r*(math.cos(a)**.82)*(1+.17*math.sin(min(1,t*2.3)*PI)*(1-t)); P.append((max(0,rr),z+h*(math.sin(a)**1.02)*(1+.10*t**6)))
    P[-1]=(0,P[-1][1]); k.lathe(P,'dome',seg or ribs*4,ribs=ribs,amp=amp,tile=1.0,jag=jag)
    if not jag: finial(k,P[-1][1]-.1,r/4)
    return P[-1][1]
def drum(k,r,z0,z1,seg=48,mat='bannai',win=0):
    k.lathe([(r*1.06,z0),(r*1.06,z0+.5)],'brick',seg,tile=2); k.lathe([(r*1.06,z0+.5),(r,z0+.6)],'brick',seg,tile=2)
    k.lathe([(r,z0+.6),(r,z1-1.3)],mat,seg,tile=2); k.lathe([(r,z1-1.3),(r*1.03,z1-1.3),(r*1.03,z1-.2)],'band',seg,tile=1.1,vscale=1/1.1,vofs=-.03/1.1); k.lathe([(r*1.03,z1-.2),(r*1.12,z1),(r*.9,z1+.02)],'brick',seg,tile=2)
def minaret(k,x,y,h,r0=1.75,r1=1.15,jag=None,seg=28):
    with k.push((x,y,0)):
        k.lathe([(r0*1.5,0),(r0*1.5,1.6),(r0*1.25,2.0),(r0*1.1,2.05)],'brick',8,tile=2,smooth=False,col=r0*1.4)
        R=lambda z:r0+(r1-r0)*z/h; z=2.0; i=0; col=True
        while z<h-3.2:
            seg_h=[3.4,.75][i%2]; z2=min(h-3,z+seg_h)
            if i%2==0: k.lathe([(R(z+(z2-z)*j/3),z+(z2-z)*j/3) for j in range(4)],'bannai',seg,tile=2,jag=jag)
            else:
                e=.1; k.lathe([(R(z),z),(R(z)+e,z+.06),(R(z2)+e,z2-.06),(R(z2),z2)],'band',seg,tile=.75,vscale=1/.75,jag=jag)
            z=z2;i+=1
            if jag and z>jag(0)+4: break
        top=min(h,max(jag(t*.3) for t in range(21))) if jag else h
        k.lathe([(r0*1.02,0),(R(top),top)],'brick',10,col=r0*1.02) if False else None
        for j in range(8):
            t0,t1=2*PI*j/8,2*PI*(j+1)/8; rr=r0*1.05; k.col([(rr*math.cos(t0),rr*math.sin(t0),0),(rr*math.cos(t1),rr*math.sin(t1),0),(rr*math.cos(t1),rr*math.sin(t1),top),(rr*math.cos(t0),rr*math.sin(t0),top)],(math.cos((t0+t1)/2),math.sin((t0+t1)/2),0))
        if jag:
            for j in range(9): a=j*.7; k.rock((math.cos(a)*r1*.55,math.sin(a)*r1*.55,jag(a)-.7),.75,'brick',j+3,sub=1)
            return
        zt=h-3; r=R(zt)
        k.lathe([(r,zt),(r*1.25,zt+.35),(r*1.3,zt+.4),(r*1.55,zt+.8),(r*1.62,zt+.85),(r*1.85,zt+1.25)],'girih',seg,tile=1); k.lathe([(r*1.85,zt+1.25),(r*1.85,zt+1.5),(0,zt+1.5)],'brick',seg,tile=2)
        for j in range(8): a=2*PI*j/8; k.pipe([(math.cos(a)*r*1.5,math.sin(a)*r*1.5,zt+1.5),(math.cos(a)*r*1.5,math.sin(a)*r*1.5,zt+3.6)],.13,'gold' if j%2 else 'dome',6)
        k.lathe([(r*1.8,zt+3.6),(r*1.85,zt+3.9),(r*1.6,zt+4.0)],'band',seg,tile=.5,vscale=2); dome(k,r*1.5,zt+3.95,2.6,ribs=16,amp=.09)
        info['lanterns'].append(world(k,(0,0,zt+2.4))+[1.5])
        k.lathe([(.01,zt+1.8),(.34,zt+2.1),(.34,zt+2.7),(.01,zt+3.0)],'lamp',8,smooth=False)
def rope(k,a,hs,kk,y,r=.2,mat='dome',z0=0): k.pipe(k.arch_path(a,hs,kk,26,y,z0),r,mat,8,twist=1.2)
def lantern(k,x,y,h=3.1):
    with k.push((x,y,0)):
        k.lathe([(.55,0),(.55,.35),(.4,.45),(.32,1.1),(.42,1.2),(.2,1.35)],'brick',8,tile=1,smooth=False,col=.42); k.pipe([(0,0,1.3),(0,0,h-.5)],.07,'gold',6)
        k.lathe([(.06,h-.55),(.3,h-.4),(.34,h-.36)],'gold',8,smooth=False); k.lathe([(.25,h-.36),(.31,h+.1),(.22,h+.32)],'lamp',8,smooth=False)
        for j in range(8): a=2*PI*j/8+PI/8; k.pipe([(math.cos(a)*.31,math.sin(a)*.31,h-.38),(math.cos(a)*.37,math.sin(a)*.37,h+.1),(math.cos(a)*.27,math.sin(a)*.27,h+.33)],.022,'gold',4)
        k.lathe([(.4,h+.3),(.3,h+.45),(.12,h+.75),(.03,h+.8),(.05,h+.9),(0,h+1.1)],'gold',8,smooth=False); info['lanterns'].append(world(k,(0,0,h))+[1.0])
def tree(k,x,y,s=1,seed=1):
    r=random.Random(seed); can=[]
    with k.push((x,y,-.1),r.random()*6):
        def br(p,d,l,rad,dep):
            pts=[p]; q=p
            for i in range(4): d=(d+V((r.uniform(-.22,.22),r.uniform(-.22,.22),r.uniform(-.02,.2)))).normalized(); q=q+d*l/4; pts.append(q)
            k.pipe(pts,lambda t:rad*(1-.45*t),'bark',7 if dep==0 else 5)
            if dep>=2: can.append(world(k,q)+[round(l*.95*s+.5,2)]); return
            n=3 if dep==0 else 2
            for i in range(n):
                a=2*PI*i/n+r.uniform(-.5,.5); sp=r.uniform(.55,.95); br(pts[-1] if i<2 else pts[-2],(d*.8+V((math.cos(a)*sp,math.sin(a)*sp,.25))).normalized(),l*r.uniform(.62,.82),rad*.55,dep+1)
        br(V((0,0,0)),V((r.uniform(-.12,.12),r.uniform(-.12,.12),1)).normalized(),2.9*s,.34*s,0)
        k.box(-.35*s,-.35*s,0,.35*s,.35*s,3,'bark',vis=False)
    info['trees'].append(can)
def colgate(x): pass
# ---------- остров
def ground(x,y):
    d=max(abs(x)-26.8,abs(y)-26.8); t=min(1,max(0,d/5)); return -.07+t*(.12+.55*N.noise(V((x*.06,y*.06,1)))+.16*N.noise(V((x*.21,y*.21,5))))
def island(k,cx,cy,cz,R,depth,seg=72,rings=14,gfun=None,seed=0,edge=.12,topmat='ground',col=False):
    def Rr(t): return R*(1+edge*N.noise(V((math.cos(t)*1.6+seed,math.sin(t)*1.6,seed)))+edge*.5*N.noise(V((math.cos(t)*5+seed,math.sin(t)*5,seed+3))))
    def P(i,j):
        t=2*PI*(j%seg)/seg; r=Rr(t)*(i/rings)**.8; x,y=cx+r*math.cos(t),cy+r*math.sin(t); z=(gfun(x,y) if gfun else .4*N.noise(V((x*.2,y*.2,seed)))); 
        if i>=rings-1: z-=.25+.5*(i==rings)
        return (x,y,cz+z)
    for i in range(rings):
        for j in range(seg):
            q=[P(i,j),P(i+1,j),P(i+1,j+1),P(i,j+1)]; 
            if i==0: q=[q[0],q[1],q[2]]
            k.face(q,topmat if i<rings-1 else 'rock',n=(0,0,1),smooth=True)
            if col: k.col(q,(0,0,1))
    dr=11
    def U(i,j):
        t=2*PI*(j%seg)/seg; u=i/dr; c=(1-u)**.72 if u<1 else 0; r=Rr(t)*(c*.98+.02); nn=N.noise(V((math.cos(t)*2.2+seed,math.sin(t)*2.2,u*4))); m=N.noise(V((math.cos(t)*6+seed,math.sin(t)*6,u*9)))
        r*=1+(.28*nn+.16*m)*min(1,u*3)*(1 if u<1 else 0); z=-depth*u**1.25*(1+.25*N.noise(V((math.cos(t)*1.3,math.sin(t)*1.3,seed+9)))); return (cx+r*math.cos(t),cy+r*math.sin(t),cz+z-.75) if i else P(rings,j)
    for i in range(dr):
        for j in range(seg):
            q=[U(i,j),U(i,j+1),U(i+1,j+1),U(i+1,j)]; c=(V(q[0])+V(q[2]))/2-V((cx,cy,cz)); 
            t=2*PI*(j+.5)/seg; rr=R; L=lambda jj,ii:(jj/seg*2*PI*R*.7,ii/dr*depth)
            k.face(q,'rock',[L(j,i),L(j+1,i),L(j+1,i+1),L(j,i+1)],(c.x,c.y,-R*.25),False)
# ---------- мир
def build(k):
    island(k,0,1.5,0,49,40,96,20,ground,3.3,.13,col=True)
    k.box(-26.5,-26.5,-.5,26.5,26.5,0,'brick',top='floor')
    for a,b,c,d in ((-26.9,-26.9,26.9,-26.5),(-26.9,26.5,26.9,26.9),(-26.9,-26.5,-26.5,26.5),(26.5,-26.5,26.9,26.5)): k.box(a,b,-.5,c,d,.06,'stone',col=False)
    n=48
    for i in range(n):
        p=[(0,0)]+[(6*math.cos(2*PI*j/n),6*math.sin(2*PI*j/n)) for j in (i,i+1)]; k.face([(x,y,.014) for x,y in p],'medal',[(.5+x/12,.5+y/12) for x,y in p],(0,0,1))
    k.lathe([(6.0,0),(6.0,.05),(6.45,.05),(6.5,0)],'stone',48,tile=2)
    # Врата солнца (+Y)
    with k.push((0,28.6,0)):
        jg=jagf(4.2,.55,.93,1.15,.1,8); h,w,a,hs,kk=23,25,7.4,8.6,1.32
        k.panel(w,h,a,hs,kk,0,3.6,'brick',soffit='bannai',jag=jg,n=36,spandrel='girih',sus=.5)
        for yy,sg in ((0,1),):
            fw=1.5; k.strip(-w/2+fw/2,0,-w/2+fw/2,h-fw,yy,fw); k.strip(w/2-fw/2,0,w/2-fw/2,13.2,yy,fw); k.strip(-w/2,h-fw/2,2.4,h-fw/2,yy,fw)
            k.strip(-w/2+fw+.35,0,-w/2+fw+.35,h-fw-.7,yy,.7,'dome'); k.strip(w/2-fw-.35,0,w/2-fw-.35,12.2,yy,.7,'dome'); k.strip(-w/2+fw,h-fw-.35,1.2,h-fw-.35,yy,.7,'dome')
        rope(k,a-.05,hs,kk,-.16,.26); rope(k,a-.05,hs,kk,3.75,.26); k.merlons(-w/2,2.0,.3,h)
        with k.push((0,3.6,0),PI): k.strip(-w/2+.75,0,-w/2+.75,13,0,1.5); k.strip(w/2-.75,0,w/2-.75,h-1.5,0,1.5)
        for i in range(12): k.rock((random.uniform(5,14),random.uniform(-3,6),random.uniform(-.1,.3)),random.uniform(.35,1.1),random.choice(['brick','brick','bannai','stone']),i+20,sub=1,col=True)
    minaret(k,-18.2,31,31); minaret(k,18.6,31,31,jag=lambda t:14.2+2.6*N.noise(V((math.cos(t)*1.5,math.sin(t)*1.5,2)))+round(2*N.noise(V((math.cos(t)*4,math.sin(t)*4,7))))*.6)
    for sx in (-1,1):
        with k.push((sx*9.6,25,0)):
            k.lathe([(1.0,0),(1.0,.4),(.6,.6),(.45,1.3),(.9,1.75),(1.15,1.9),(1.15,2.05),(.95,2.05),(.8,1.85),(0,1.8)],'gold',12,smooth=False,col=.95); info['braziers'].append(world(k,(0,0,2.1)))
    # Медресе (-Y)
    with k.push((0,-26.9,0),PI):
        w,h,a,hs,kk=19,18.5,5.4,7.6,1.3
        k.panel(w,h,a,hs,kk,-1.5,7.2,'bannai',soffit='girih',n=30,spandrel='girih',sus=.5,back=False)
        k.frame(w,h,1.4,-1.5); k.frame(w-2.8,h-1.4,.55,-1.5,mat='dome',th=.2); k.frame(w-3.9,h-1.95,.8,-1.5); rope(k,a-.03,hs,kk,-1.62,.24); k.merlons(-w/2,w/2,-1.3,h,1.0,1.2)
        k.muqarnas(a+.02,hs,kk,4.8,.8,8,16)
        k.panel(2*a,hs+.6,1.75,3.0,1.2,5.4,.5,'girih',us=.5,back=False); k.face([(-1.8,5.85,0),(1.8,5.85,0),(1.8,5.85,5.2),(-1.8,5.85,5.2)],'wood',n=(0,-1,0)); k.box(-a,5.5,0,a,5.9,hs,'brick',vis=False); rope(k,1.75,3.0,1.2,5.33,.1)
        for sg in (-1,1): 
            for y0 in (.2,2.8): 
                x=sg*(a-.02); k.face([(x,y0,.5),(x,y0+2,.5),(x,y0+2,5),(x,y0,5)],'dome',n=(-sg,0,0))
        k.box(-w/2,5.7,0,w/2,8,h,'brick'); 
        for sg in (-1,1):
            x0,x1=(9.5,25.5) if sg>0 else (-25.5,-9.5); k.box(x0,2,0,x1,9,7.2,'brick',top='floor')
            for i in range(4):
                for t in range(2):
                    with k.push((x0+2+4*i,0,3.4*t)):
                        k.panel(4,3.4,1.35,1.35,1.2,1,1.0,'brick',soffit='brick',n=12,spandrel='girih',back=False,sides=False,col=False); rope(k,1.35,1.35,1.2,.95,.07)
                        k.face([(-1.4,1.98,0),(1.4,1.98,0),(1.4,1.98,3.1),(-1.4,1.98,3.1)],'wood' if t==0 else 'girih',n=(0,-1,0),us=1.0)
            k.box(x0,1,0,x1,2.05,7.2,'brick',vis=False); k.box(x0,.95,6.8,x1,2.05,7.2,'brick',top='floor'); k.strip(x0,3.4,x1,3.4,1.0,.34,th=.06); k.strip(x0,6.85,x1,6.85,.95,.6); k.merlons(x0,x1,1.0,7.2,.8,1.0); k.box(x0,1.0,7.2,x1,1.35,7.9,'brick',vis=False)
            k.box(x0,9,0,x1,17,8.6,'brick',top='floor'); 
            with k.push((sg*17.5,13,0)): drum(k,3.5,8.6,11.8); dome(k,3.75,11.8,5.4,28)
        k.box(-9.5,8,0,9.5,20,9.5,'brick')
        with k.push((0,14,0)): drum(k,6.2,9.5,18.2); dome(k,6.7,18.2,9.6,44)
    minaret(k,-28.6,-27.6,21,1.6,1.1); minaret(k,28.6,-27.6,21,1.6,1.1)
    # Аркада (-X)
    with k.push((-27.4,2,0),PI/2):
        for i in range(5):
            with k.push((-12+6*i,0,0)):
                last=(i==4); k.panel(6,6.2,2.15,2.5,1.25,0,3.2,'brick',soffit='bannai',n=16,spandrel='girih',sus=.5,jag=jagf(9,.5,.85,1.9,-.2,7) if last else None,sides=(i in (0,4)))
                rope(k,2.15,2.5,1.25,-.08,.1); rope(k,2.15,2.5,1.25,3.28,.1)
                if not last:
                    k.strip(-3,5.9,3,5.9,0,.6); k.face([(-3,0,6.205),(3,0,6.205),(3,3.2,6.205),(-3,3.2,6.205)],'floor',n=(0,0,1)); k.merlons(-3,3,0,6.2,.7,.8,.3); k.merlons(-3,3,2.9,6.2,.7,.8,.3)
                for sg in (-1,1): k.strip(sg*2.58,0,sg*2.58,4.9,0,.5,'dome' if i%2 else 'band',.06)
        ns=20
        for i in range(ns): z=6.2*(1-i/ns); k.box(-15-(i+1)*.55,0,0,-15-i*.55,3.2,z,'brick',top='stone',col=False)
        L=ns*.55; k.col([(-15,0,6.2),(-15,3.2,6.2),(-15-L,3.2,0),(-15-L,0,0)],(0,0,1)); 
        for y in (0,3.2): k.col([(-15,y,0),(-15,y,6.2),(-15-L,y,0)],(0,-1 if y==0 else 1,0))
        for i in range(9): k.rock((random.uniform(11,17),random.uniform(-2.5,5),.1),random.uniform(.3,.95),random.choice(['brick','bannai','stone']),i+60,sub=1,col=True)
    # Сад за аркадой
    with k.push((-39,0,0)):
        k.box(-3.6,-7,-.3,3.6,7,.35,'stone',col=True); k.face([(-3.0,-6.4,.36),(3.0,-6.4,.36),(3.0,6.4,.36),(-3.0,6.4,.36)],'water',n=(0,0,1))
        for a,b,c,d in ((-3.6,-7,3.6,-6.4),(-3.6,6.4,3.6,7),(-3.6,-6.4,-3,6.4),(3,-6.4,3.6,6.4)): k.box(a,b,.3,c,d,.6,'stone',top='dome')
    for i,(x,y,s) in enumerate(((-35,-13,1.15),(-42,-9,1.0),(-36,14,1.2),(-43,8.5,.9),(-34.5,24,.95))): tree(k,x,y,s,i+11)
    # Мавзолей (+X)
    with k.push((36.5,1,0),-PI/2):
        R=9.2
        for i in range(8):
            with k.push((0,0,0),i*PI/4):
                s=2*R*math.tan(PI/8); 
                if i==0: continue
                k.panel(s,9.4,2.3,3.6,1.3,-R,1.0,'bannai',soffit='girih',n=14,spandrel='girih',sus=.5,back=False,sides=False,col=False); rope(k,2.3,3.6,1.3,-R-.05,.12); k.frame(s,9.4,.7,-R,th=.08)
                k.face([(-2.4,-R+.98,0),(2.4,-R+.98,0),(2.4,-R+.98,7),(-2.4,-R+.98,7)],'girih',n=(0,-1,0),us=.5); k.box(-s/2,-R,0,s/2,-R+1.5,9.4,'brick',vis=False)
        w=11; k.panel(w,13,3.3,5.2,1.3,-R-2.2,3.2,'bannai',soffit='girih',n=24,spandrel='girih',sus=.5,back=False); k.frame(w,13,1.0,-R-2.2); k.frame(w-2,12,.45,-R-2.2,mat='dome',th=.18); rope(k,3.3,5.2,1.3,-R-2.3,.17); k.merlons(-w/2,w/2,-R-2.1,13,.8,1.0); k.muqarnas(3.32,5.2,1.3,2.6,-R-1.6,6,12)
        k.face([(-3.4,-R+.95,0),(3.4,-R+.95,0),(3.4,-R+.95,10),(-3.4,-R+.95,10)],'wood',n=(0,-1,0)); k.box(-w/2,-R+1,0,w/2,-R+2.5,13,'brick'); k.box(-3.4,-R+.9,0,3.4,-R+1.2,10,'brick',vis=False)
        for i in range(8):
            a0,a1=PI/8+i*PI/4,PI/8+(i+1)*PI/4; c=R/math.cos(PI/8); k.face([(0,0,9.4),(c*math.cos(a0),c*math.sin(a0),9.4),(c*math.cos(a1),c*math.sin(a1),9.4)],'floor',n=(0,0,1)); k.col([(0,0,9.4),(c*math.cos(a0),c*math.sin(a0),9.4),(c*math.cos(a1),c*math.sin(a1),9.4)],(0,0,1))
        drum(k,6.4,9.4,15.6); dome(k,7.0,15.6,10.5,48,amp=.1)
    for i,(x,y,s) in enumerate(((31.5,18,1.1),(38,19,1.0),(31,-16,1.05),(40,-14,1.1),(35,-21,.8))): tree(k,x,y,s,i+31)
    # Площадь: укрытия
    for i,(x,y,r) in enumerate(((-12,9,.2),(13,-8,-.3),(-10,-13,1.4),(12,13,1.75))):
        with k.push((x,y,0),r): k.box(-1.9,-.75,0,1.9,.75,.95,'brick',top='ground'); k.box(-2,-.85,.95,2,-.6,1.1,'stone'); k.box(-2,.6,.95,2,.85,1.1,'stone'); k.box(-2,-.6,.95,-1.75,.6,1.1,'stone'); k.box(1.75,-.6,.95,2,.6,1.1,'stone'); k.strip(-1.9,.5,1.9,.5,-.75,.5,th=.05); 
        with k.push((x,y,0),r+PI): k.strip(-1.9,.5,1.9,.5,-.75,.5,th=.05)
    k.stack.append(k.T@M.Translation(V((16.5,17.8,1.15)))@M.Rotation(.5,4,'Z')@M.Rotation(PI/2,4,'X')) # упавший кусок минарета
    jl=lambda t:3.4+.8*N.noise(V((math.cos(t)*3,math.sin(t)*3,1))); k.lathe([(1.45,-3+.5*i) for i in range(12)],'bannai',24,tile=2,jag=jl); k.lathe([(1.55,-2),(1.6,-1.9),(1.6,-1.2),(1.5,-1.1)],'band',24,tile=.75,vscale=1.3); k.lathe([(1.2,3.0),(1.2,-3),(1.45,-3)],'brick',24,tile=2)
    for j in range(8): t0,t1=2*PI*j/8,2*PI*(j+1)/8; k.col([(1.5*math.cos(t0),1.5*math.sin(t0),-3),(1.5*math.cos(t1),1.5*math.sin(t1),-3),(1.5*math.cos(t1),1.5*math.sin(t1),3),(1.5*math.cos(t0),1.5*math.sin(t0),3)],(math.cos((t0+t1)/2),math.sin((t0+t1)/2),0)); [k.col([(0,0,z),(1.5*math.cos(t0),1.5*math.sin(t0),z),(1.5*math.cos(t1),1.5*math.sin(t1),z)],(0,0,z)) for z in (-3,3)]
    k.stack.pop()
    for i,(x,y,h) in enumerate(((-18,-5,3.4),(-19,14,1.7),(19.5,3,4.2),(8,19,1.2),(-6,17.5,2.4),(19,-17,2.0))):
        with k.push((x,y,0)): k.lathe([(.85,0),(.85,.3),(.62,.5),(.55,.6),(.5,h*.7),(.46,h)],'stone',14,tile=2,jag=lambda t,h=h,i=i:h-.25+.5*N.noise(V((math.cos(t)*2+i,math.sin(t)*2,1))),col=.6); k.face([(.45*math.cos(a*PI/5),.45*math.sin(a*PI/5),h-.25) for a in range(10)],'stone',n=(0,0,1)); 
    for i in range(26):
        a=random.uniform(0,2*PI); r=random.uniform(12,25); k.rock((math.cos(a)*r,math.sin(a)*r,.02),random.uniform(.1,.32),random.choice(['brick','bannai','stone','dome']),i+90,sub=1)
    for x,y in ((6,-20.5),(-6,-20.5),(-21.5,-12),(-21.5,8),(21.5,-10),(21.5,9.5),(-13.5,20.5)): lantern(k,x,y)
    lantern(k,-33,3.5); lantern(k,-33,-3.5); lantern(k,30.5,-10); lantern(k,30.5,12)
    # край: низкие обломанные стены
    for i in range(30):
        t=2*PI*i/30; r=45.5+3*N.noise(V((math.cos(t)*1.6+3.3,math.sin(t)*1.6,3.3))); x,y=r*math.cos(t),1.5+r*math.sin(t)
        if abs(x)<13 and y>30 or i%5==2: continue
        k.rock((x,y,.1),random.uniform(.7,1.9),random.choice(['rock','rock','stone']),i+140,sq=(1,1,random.uniform(.6,1.3)),sub=1,col=True)
    info['pads']=[dict(p=[-22,0,-19],to=[-29,6.6,-8]),dict(p=[22,0,21],to=[17.5,7.6,32]),dict(p=[-22,0,21],to=[-17.5,7.6,32]),dict(p=[22.5,0,-22.5],to=[22,0,-22],up=1)]
    info['spawns']=[[0,0,-38],[-36,0,-24],[-41,0,2],[-33,0,20],[33,0,-24],[41,0,-18],[33,0,22],[0,0,22],[-20,0,-20],[20,0,20],[24,0,-3],[-24,0,8]]
    info['starts']=[[0,0,9],[-4,0,11],[4,0,11],[0,0,14],[-7,0,8],[7,0,8]]
def ruin(k,kind,R):
    if kind==0: drum(k,R*.42,0,R*.5,24); dome(k,R*.45,R*.5,R*.62,20)
    elif kind==1:
        w,h=R*1.1,R*1.2; k.panel(w,h,R*.3,R*.42,1.3,-.8,R*.16,'brick',soffit='bannai',jag=jagf(R,.5,.95,2.2,.3,7),n=20,spandrel='girih',sus=.4); rope(k,R*.3,R*.42,1.3,-.9,.16)
    elif kind==2: minaret(k,0,0,R*2.4,R*.16,R*.1,seg=16)
    elif kind==3: minaret(k,R*.3,0,R*1.9,R*.16,R*.1,jag=lambda t:R*1.1+2*N.noise(V((math.cos(t)*2,math.sin(t)*2,R))),seg=16); k.box(-R*.55,-R*.3,0,R*.1,R*.3,R*.45,'brick'); k.push((-R*.22,0,0)); dome(k,R*.27,R*.45,R*.4,16); k.stack.pop()
def far(k):
    for i,(ang,d,z,R,kind) in enumerate(((62,95,-6,13,3),(118,110,4,15,0),(35,150,14,17,2),(150,135,-10,16,1),(178,100,6,11,0),(205,140,-4,18,3),(240,120,12,12,1),(300,125,-8,15,2),(330,105,9,12,0),(5,120,-2,14,1),(84,210,-16,20,0),(100,175,22,9,1),(270,165,2,20,3))):
        a=math.radians(ang); x,y=d*math.cos(a),d*math.sin(a); island(k,x,y,z,R,R*1.3,26,5,None,i*2.7+1,.25)
        with k.push((x,y,z),a+PI/2+.4*(i%3-1)): ruin(k,kind,R)
    for i in range(46):
        a=random.uniform(0,2*PI); d=random.uniform(60,190); s=random.uniform(1,4.5); k.rock((d*math.cos(a),d*math.sin(a),random.uniform(-28,26)),s,random.choice(['rock','rock','brick']),i+300,sq=(1,1,random.uniform(.6,1.4)),sub=1)
def to_obj(k,name):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in k.v],[],k.f); uv=me.uv_layers.new(name='UVMap'); d=[c for f in k.uv for p in f for c in p]; uv.data.foreach_set('uv',d)
    for m in k.mats: me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
    me.polygons.foreach_set('material_index',k.m); me.polygons.foreach_set('use_smooth',k.sm); me.update(); o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
    import bmesh
    bm=bmesh.new(); bm.from_mesh(me); 
    # сварка только гладких граней, чтобы сгладить купола и трубы
    vs={v for f in bm.faces if f.smooth for v in f.verts}; bmesh.ops.remove_doubles(bm,verts=list(vs),dist=.0008); bm.to_mesh(me); bm.free(); return o
if __name__=='__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build(K); st=to_obj(K,'static'); c=bpy.data.meshes.new('collision'); c.from_pydata([tuple(v) for v in K.cv],[],K.cf); co=bpy.data.objects.new('collision',c); bpy.context.scene.collection.objects.link(co)
    F=Kit(); nl=len(info['lanterns']); far(F); info['farLamps']=info['lanterns'][nl:]; info['lanterns']=info['lanterns'][:nl]; to_obj(F,'far')
    # парящие обломки
    r=random.Random(5)
    for i in range(22):
        k=Kit(); big=i<8; s=r.uniform(.8,1.7) if big else r.uniform(.25,.7); k.rock((0,0,0),s,['brick','bannai','girih','brick'][i%4],i+400,sq=(1,.75,.8),sub=1,rough=.5); o=to_obj(k,f'float_{i}')
        if i<14: a=r.uniform(0,6.28); o.location=(18.6+math.cos(a)*r.uniform(.3,4),31+math.sin(a)*r.uniform(.3,4),17+i*.95)
        else: o.location=(r.uniform(4,13),30+r.uniform(-2,2),r.uniform(19,27))
        o.rotation_euler=(r.uniform(0,6),r.uniform(0,6),r.uniform(0,6))
    print('STATIC tris',sum(len(f)-2 for f in K.f),'FAR',sum(len(f)-2 for f in F.f),'COL',sum(len(f)-2 for f in K.cf),'mats',K.mats)
    json.dump(info,open(PUB+'/level.json','w')); bpy.ops.wm.save_as_mainfile(filepath=HERE+'/level.blend',compress=True)
