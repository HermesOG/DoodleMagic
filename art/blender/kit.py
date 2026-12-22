"""Конструктор геометрии: собирает всё в один меш с материалами и UV в метрах."""
import math, random
from mathutils import Vector as V, Matrix as M, noise as N
PI=math.pi
class Kit:
    def __init__(s): s.v=[];s.f=[];s.uv=[];s.m=[];s.sm=[];s.stack=[M.Identity(4)];s.mats=[];s.cv=[];s.cf=[];s.cs=0.0
    @property
    def T(s): return s.stack[-1]
    def push(s,loc=(0,0,0),rz=0,sc=1): s.stack.append(s.T@M.Translation(V(loc))@M.Rotation(rz,4,'Z')@M.Scale(sc,4)); return s
    def __enter__(s): return s
    def __exit__(s,*a): s.stack.pop()
    def mi(s,m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def face(s,pts,mat,uv=None,n=None,smooth=False,us=1.0):
        pts=[V(p) for p in pts]
        nn=V((0,0,0))
        for i in range(len(pts)):
            a=pts[i];b=pts[(i+1)%len(pts)]; nn+=a.cross(b)
        if nn.length<1e-9: return
        nn.normalize()
        if n is not None and nn.dot(V(n))<0: pts.reverse(); nn=-nn; uv=list(reversed(uv)) if uv else None
        if uv is None:
            ax=max(range(3),key=lambda i:abs(nn[i])); 
            uv=[((p.x,p.y) if ax==2 else (p.y,p.z) if ax==0 else (p.x,p.z)) for p in pts]; uv=[(a*us,b*us) for a,b in uv]
        k=len(s.v); s.v+= [s.T@p for p in pts]; s.f.append(list(range(k,k+len(pts)))); s.uv.append(uv); s.m.append(s.mi(mat)); s.sm.append(smooth)
    def col(s,pts,n=None):
        pts=[V(p) for p in pts]
        if n is not None and (pts[1]-pts[0]).cross(pts[2]-pts[0]).dot(V(n))<0: pts.reverse()
        k=len(s.cv); s.cv+=[s.T@p for p in pts]; s.cf.append(list(range(k,k+len(pts))))
    def box(s,x0,y0,z0,x1,y1,z1,mat,top=None,col=True,vis=True,bottom=False,us=1.0,bev=0.0):
        q=[([(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)],(0,-1,0)),([(x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1)],(0,1,0)),
           ([(x0,y0,z0),(x0,y1,z0),(x0,y1,z1),(x0,y0,z1)],(-1,0,0)),([(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)],(1,0,0)),
           ([(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)],(0,0,1)),([(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0)],(0,0,-1))]
        for i,(p,n) in enumerate(q):
            if vis and (i<5 or bottom): s.face(p,(top or mat) if i==4 else mat,n=n,us=us)
            if col: s.col(p,n)
    def lathe(s,prof,mat,seg=32,ribs=0,amp=.05,tile=1.0,jag=None,smooth=True,u0=0,u1=2*PI,vofs=0,uscale=None,vscale=1.0,col=False):
        rr=max(r for r,_ in prof); full=2*PI*rr/tile; cnt=max(1,round(full*(uscale or 1))); L=[0]
        for i in range(1,len(prof)): L.append(L[-1]+math.hypot(prof[i][0]-prof[i-1][0],prof[i][1]-prof[i-1][1]))
        def P(i,j):
            t=u0+(u1-u0)*j/seg; r,z=prof[i]
            if ribs: r*=1+amp*(abs(math.cos(t*ribs/2))-.5)
            if jag: z=min(z,jag(t))
            return (r*math.cos(t),r*math.sin(t),z)
        for i in range(len(prof)-1):
            for j in range(seg):
                a,b,c,d=P(i,j),P(i,j+1),P(i+1,j+1),P(i+1,j)
                if jag and abs(a[2]-d[2])<1e-5 and abs(b[2]-c[2])<1e-5: continue
                tm=u0+(u1-u0)*(j+.5)/seg; dr=prof[i+1][0]-prof[i][0]; dz=prof[i+1][1]-prof[i][1]; ln=math.hypot(dr,dz) or 1
                n=(math.cos(tm)*dz/ln,math.sin(tm)*dz/ln,-dr/ln)
                u=lambda jj:jj/seg*cnt*tile; w=lambda ii:(L[ii]*vscale+vofs)
                pts=[a,b,c,d]; uv=[(u(j),w(i)),(u(j+1),w(i)),(u(j+1),w(i+1)),(u(j),w(i+1))]
                if prof[i+1][0]<1e-4: pts=pts[:3]; uv=uv[:3]
                elif prof[i][0]<1e-4: pts=[a,c,d]; uv=[uv[0],uv[2],uv[3]]
                s.face(pts,mat,uv,n,smooth)
        if col:
            sg=10; R=[p for p in prof]
            for j in range(sg):
                t0,t1=2*PI*j/sg,2*PI*(j+1)/sg; zz0,zz1=prof[0][1],prof[-1][1]
                if jag: zz1=min(zz1,min(jag(t0),jag(t1)))
                r0=max(prof[0][0],prof[-1][0]) if col is True else col; tm=(t0+t1)/2
                s.col([(r0*math.cos(t0),r0*math.sin(t0),zz0),(r0*math.cos(t1),r0*math.sin(t1),zz0),(r0*math.cos(t1),r0*math.sin(t1),zz1),(r0*math.cos(t0),r0*math.sin(t0),zz1)],(math.cos(tm),math.sin(tm),0))
                s.col([(0,0,zz1),(r0*math.cos(t0),r0*math.sin(t0),zz1),(r0*math.cos(t1),r0*math.sin(t1),zz1)],(0,0,1))
    def pipe(s,path,r,mat,seg=8,twist=0,tile=1.0):
        path=[V(p) for p in path]; rings=[];L=0;Ls=[]
        for i,p in enumerate(path):
            t=(path[min(i+1,len(path)-1)]-path[max(i-1,0)]).normalized(); a=t.orthogonal().normalized() if i==0 else (rings[-1][1]-t*rings[-1][1].dot(t)).normalized(); b=t.cross(a)
            if i: L+=(p-path[i-1]).length
            Ls.append(L); rr=r(i/(len(path)-1)) if callable(r) else r
            rings.append(([p+(a*math.cos(2*PI*k/seg+twist*L)+b*math.sin(2*PI*k/seg+twist*L))*rr for k in range(seg)],a,p))
        for i in range(len(path)-1):
            for k in range(seg):
                A,B=rings[i][0],rings[i+1][0]; q=[A[k],A[(k+1)%seg],B[(k+1)%seg],B[k]]; c=(rings[i][2]+rings[i+1][2])/2
                s.face(q,mat,[(k/seg*.5,Ls[i]),((k+1)/seg*.5,Ls[i]),((k+1)/seg*.5,Ls[i+1]),(k/seg*.5,Ls[i+1])],(q[0]+q[2])/2-c,True)
    # --- арки
    @staticmethod
    def rho(a,k,phi): R=k*a;e=R-a;c=abs(math.cos(phi)); return -e*c+math.sqrt(max(0,e*e*c*c+R*R-e*e))
    def arch_path(s,a,hs,k,n=18,y=0,z0=0):
        P=[(-a,y,z0),(-a,y,hs*.5)]
        for i in range(n+1):
            ph=PI*(1-i/n); r=s.rho(a,k,ph); P.append((r*math.cos(ph),y,hs+r*math.sin(ph)))
        return P+[(a,y,hs*.5),(a,y,z0)]
    def panel(s,w,h,a,hs,k,y,d,mat,soffit=None,jag=None,n=20,back=True,spandrel=None,us=1.0,sus=1.0,col=True,sides=True,z0=0):
        """стена с проёмом-аркой: лицом к -Y, толщина d; jag(phi)->0..1 обламывает край"""
        soffit=soffit or mat; hw=w/2; pc=math.atan2(h-hs,hw); ang=sorted({PI*i/n for i in range(n+1)}|{pc,PI-pc},reverse=True)
        inn=[];out=[]
        for ph in ang:
            r=s.rho(a,k,ph); c,sn=math.cos(ph),math.sin(ph); ro=min(hw/max(1e-6,abs(c)),(h-hs)/max(1e-6,sn))
            if jag: ro=max(r+.45,ro*jag(ph))
            inn.append((r*c,hs+r*sn)); out.append((ro*c,hs+ro*sn))
        for yy,nn in ((y,(0,-1,0)),(y+d,(0,1,0))):
            if nn[1]>0 and not back: continue
            for sg in (-1,1): s.face([(sg*hw,yy,z0),(sg*a,yy,z0),(sg*a,yy,hs),(sg*hw,yy,hs)],mat,n=nn,us=us)
            for i in range(len(ang)-1):
                A,B,C,D=inn[i],inn[i+1],out[i+1],out[i]
                s.face([(A[0],yy,A[1]),(B[0],yy,B[1]),(C[0],yy,C[1]),(D[0],yy,D[1])],spandrel or mat,n=nn,us=sus if spandrel else us)
        L=hs
        for sg in (-1,1): s.face([(sg*a,y,z0),(sg*a,y+d,z0),(sg*a,y+d,hs),(sg*a,y,hs)],soffit,n=(-sg,0,0),uv=[(0,0),(d,0),(d,hs),(0,hs)])
        for i in range(len(ang)-1):
            A,B,C,D=inn[i],inn[i+1],out[i+1],out[i]; l=math.hypot(B[0]-A[0],B[1]-A[1]); m=((A[0]+B[0])/2,(A[1]+B[1])/2-hs)
            s.face([(A[0],y,A[1]),(A[0],y+d,A[1]),(B[0],y+d,B[1]),(B[0],y,B[1])],soffit,[(0,L),(d,L),(d,L+l),(0,L+l)],(-m[0],0,-m[1]),True); L+=l
            m=((C[0]+D[0])/2,(C[1]+D[1])/2-hs); top=abs(C[1]-D[1])<.02 and abs(C[1]-h)<.01
            s.face([(D[0],y,D[1]),(D[0],y+d,D[1]),(C[0],y+d,C[1]),(C[0],y,C[1])],mat,n=(m[0],0,m[1]) if not top else (0,0,1),us=us)
        if sides:
            for sg in (-1,1): s.face([(sg*hw,y,z0),(sg*hw,y+d,z0),(sg*hw,y+d,hs),(sg*hw,y,hs)],mat,n=(sg,0,0),us=us)
        if col:
            for sg in (-1,1):
                x0,x1=sorted((sg*hw,sg*a)); s.box(x0,y,z0,x1,y+d,hs,mat,vis=False)
            st=max(1,len(ang)//8); idx=list(range(0,len(ang),st)); 
            if idx[-1]!=len(ang)-1: idx.append(len(ang)-1)
            for a_,b_ in zip(idx,idx[1:]):
                A,B,C,D=inn[a_],inn[b_],out[b_],out[a_]; m=((A[0]+B[0])/2,(A[1]+B[1])/2-hs)
                s.col([(A[0],y,A[1]),(A[0],y+d,A[1]),(B[0],y+d,B[1]),(B[0],y,B[1])],(-m[0],0,-m[1])); s.col([(D[0],y,D[1]),(D[0],y+d,D[1]),(C[0],y+d,C[1]),(C[0],y,C[1])],(m[0],0,m[1]))
                for yy,nn in ((y,(0,-1,0)),(y+d,(0,1,0))): s.col([(A[0],yy,A[1]),(B[0],yy,B[1]),(C[0],yy,C[1]),(D[0],yy,D[1])],nn)
    def strip(s,x0,z0,x1,z1,y,w,mat='band',th=.12,flip=False,us=1.0):
        """лента орнамента по фасаду (лицом к -Y) от точки к точке, ширина w"""
        p,q=V((x0,y,z0)),V((x1,y,z1)); d=(q-p); L=d.length; d.normalize(); up=V((-d.z,0,d.x))*(w/2); o=V((0,-th,0)); k=L/w*us; k=max(1,round(k))
        s.face([p-up+o,q-up+o,q+up+o,p+up+o],mat,[(0,0),(k,0),(k,1),(0,1)],(0,-1,0))
        for a,b,n in ((p-up,q-up,-up),(q+up,p+up,up)): s.face([a+o,b+o,b,a],'brick',n=n)
        for c,n in ((p,-d),(q,d)): s.face([c-up+o,c+up+o,c+up,c-up],'brick',n=n)
    def frame(s,w,h,fw,y,z0=0,mat='band',th=.12):
        s.strip(-w/2+fw/2,z0,-w/2+fw/2,h-fw,y,fw,mat,th); s.strip(w/2-fw/2,z0,w/2-fw/2,h-fw,y,fw,mat,th); s.strip(-w/2,h-fw/2,w/2,h-fw/2,y,fw,mat,th)
    def muqarnas(s,a,hs,k,D,y,tiers=7,cells=18,mat='girih'):
        """ячеистый полукупол в глубине айвана"""
        def P(i,j):
            v=i/tiers; u=j/(cells*2); ph=PI*(1-u); r=s.rho(a,k,ph); sc=math.cos(v*PI/2*.97)
            z=abs(((j+(i%2)*1.0)%2)-1); bump=(1-.10*z*(1 if 0<i<tiers else 0)); zz=hs+r*math.sin(ph)*sc*bump
            return V((r*math.cos(ph)*sc*bump,y+D*math.sin(v*PI/2),zz))
        for i in range(tiers):
            for j in range(cells*2):
                a0,b0,c0,d0=P(i,j),P(i,j+1),P(i+1,j+1),P(i+1,j); step=V((0,0,-.0))
                f=mat if (i%2==0) else 'dome'
                c=(a0+c0)/2; inn=V((0,y,hs))-c
                for t in ((a0,b0,c0),(a0,c0,d0)): s.face(list(t),f,n=inn,us=.9)
    def merlons(s,x0,x1,y,z,w=.8,h=.9,d=.35,mat='brick'):
        n=int((x1-x0)/(w*1.45)); g=(x1-x0)/max(1,n)
        for i in range(n):
            c=x0+(i+.5)*g; p=[(c-w/2,z),(c+w/2,z),(c+w/2,z+h*.55),(c,z+h),(c-w/2,z+h*.55)]
            s.face([(a,y,b) for a,b in p],mat,n=(0,-1,0)); s.face([(a,y+d,b) for a,b in p],mat,n=(0,1,0))
            for (a,b),(e,f) in zip(p,p[1:]+p[:1]):
                if b==z and f==z: continue
                s.face([(a,y,b),(e,y,f),(e,y+d,f),(a,y+d,b)],mat,n=((a+e)/2-c,0,(b+f)/2-z-h*.35))
    def rock(s,c,r,mat,seed,sq=(1,1,1),sub=2,rough=.35,col=False,us=1.0):
        import bmesh
        bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1); c=V(c); o=V((seed*3.1,seed*1.7,seed*.9))
        for vv in bm.verts:
            p=vv.co.copy(); k=1+rough*N.noise(p*1.3+o)+rough*.5*N.noise(p*3+o); q=p*k
            for ax in range(3): q[ax]=round(q[ax]*3.2)/3.2*.35+q[ax]*.65
            vv.co=V((q.x*sq[0],q.y*sq[1],q.z*sq[2]))*r+c
        bm.normal_update()
        for f in bm.faces:
            pts=[v.co.copy() for v in f.verts]; s.face(pts,mat,n=f.normal,us=us)
            if col: s.col(pts,f.normal)
        bm.free()
