"""글자·풍선·지시선 자동 배치: 다 그린 뒤 save()에서 한 번에 자리를 정한다 (그림 좌표 mm).
쓰는 법: Solver(sheet, jobs).run() → 자리를 못 찾은 목록. jobs의 k는 title / dim / note / weld / ball."""
import numpy as np
from matplotlib.patches import Circle, Polygon
from matplotlib.text import Text, Annotation
FR=(10.8,10.8,409.2,286.2)
def segs_of(a):
    S=[]
    for l in a.lines:
        if l.get_marker() not in (None,'None',''): continue
        q=np.asarray(l.get_xydata(),float)
        if len(q)>1:
            s=np.c_[q[:-1],q[1:]]; S.append(s[np.isfinite(s).all(1)])
    for p in a.patches:
        if hasattr(p,'get_xy') and p.__class__.__name__=='Rectangle':
            x,y=p.get_xy(); w,h=p.get_width(),p.get_height(); S.append(np.array([[x,y,x+w,y],[x,y+h,x+w,y+h],[x,y,x,y+h],[x+w,y,x+w,y+h]],float))
    return np.concatenate(S) if S else np.zeros((0,4))
def hit(S,b):
    """선분들이 상자 b를 지나는지 (벡터 계산)"""
    if not len(S): return np.zeros(0,bool)
    x0,y0,x1,y1=b; t0=np.zeros(len(S)); t1=np.ones(len(S)); ok=np.ones(len(S),bool)
    for i,lo,hi in ((0,x0,x1),(1,y0,y1)):
        d=S[:,i+2]-S[:,i]; z=np.abs(d)<1e-12
        ok&=~(z&((S[:,i]<lo)|(S[:,i]>hi)))
        dd=np.where(z,1,d); u=(lo-S[:,i])/dd; v=(hi-S[:,i])/dd
        t0=np.where(z,t0,np.maximum(t0,np.minimum(u,v))); t1=np.where(z,t1,np.minimum(t1,np.maximum(u,v)))
    return ok&(t0<=t1)
def ov(a,b,m=0.): return min(a[2],b[2])-max(a[0],b[0])>-m and min(a[3],b[3])-max(a[1],b[1])>-m
class Solver:
    def __init__(s,sheet,jobs):
        s.a=sheet.ax; s.f=sheet.fig; s.f.canvas.draw(); s.r=s.f.canvas.get_renderer(); s.inv=s.a.transData.inverted()
        s.S=segs_of(s.a); s.T=[]
        for t in s.a.texts:
            if t.get_text().strip(): s.T.append(s.ext(t))
        s.B=[]; s.L=np.zeros((0,4)); s.jobs=jobs; s.bad=[]
    def ext(s,t):
        bb=Text.get_window_extent(t,s.r); (x0,y0),(x1,y1)=s.inv.transform([(bb.x0,bb.y0),(bb.x1,bb.y1)]); return (x0,y0,x1,y1)
    def size(s,txt,fs,weight='normal'):
        t=s.a.text(0,0,txt,fontsize=fs,weight=weight); b=s.ext(t); t.remove(); return b[2]-b[0],b[3]-b[1]
    def cost(s,b,lead=None,lw=3.):
        c=0.
        if b[0]<FR[0] or b[1]<FR[1] or b[2]>FR[2] or b[3]>FR[3]: c+=1000
        if b[2]>225 and b[1]<44.5: c+=1000
        if b[1]<27: c+=1000 if b[0]<222 else 0
        c+=400*sum(ov(b,t,0.25) for t in s.T); c+=200*hit(s.L,b).sum(); c+=min(60,lw*10)*min(6,hit(s.S,b).sum())
        for q,r in s.B:
            dx=max(b[0]-q[0],0,q[0]-b[2]); dy=max(b[1]-q[1],0,q[1]-b[3])
            if np.hypot(dx,dy)<r+.3: c+=400
        if lead is not None:
            L=np.array([lead],float)
            c+=300*sum(hit(L,t)[0] for t in s.T)
            for q,r in s.B:
                if hit(L,(q[0]-r*.8,q[1]-r*.8,q[0]+r*.8,q[1]+r*.8))[0]: c+=300
            c+=0.15*np.hypot(L[0,2]-L[0,0],L[0,3]-L[0,1])
            for e in s.L:   # 지시선끼리 교차
                p,q,u,v=L[0,:2],L[0,2:],e[:2],e[2:]; cr=lambda a,b,c_:(b[0]-a[0])*(c_[1]-a[1])-(b[1]-a[1])*(c_[0]-a[0])
                if cr(p,q,u)*cr(p,q,v)<0 and cr(u,v,p)*cr(u,v,q)<0: c+=40
        return c
    def done(s,b,why,c,lead=None):
        s.T.append(b)
        if lead is not None: s.L=np.r_[s.L,np.array([lead],float)]
        if c>=100: s.bad.append((why,round(c)))
    def run(s):
        order={'dim':0,'title':1,'note':2,'weld':3,'ball':4}
        for j in sorted(s.jobs,key=lambda j:order[j['k']]): getattr(s,j['k'])(j)
        return s.bad
    def title(s,j):
        w,h=s.size(j['t'],j['fs'],'bold'); best=None; y0=j['y']
        for d in s.jobs:   # 그림 위쪽 치수선보다 위에 둠
            if d['k']=='dim' and not d['v'] and d['up'] and j['y']-3.9<d['q']<j['y']+22 and min(d['p'])<j['x']+w/2 and max(d['p'])>j['x']-w/2: y0=max(y0,d['q']+4.2)
        for i in range(24):
            y=y0+i*1.0
            for dx in (0,-10,10):
                b=(j['x']-w/2+dx,y,j['x']+w/2+dx,y+h); c=s.cost(b)+i*.6+abs(dx)*.3
                if best is None or c<best[0]: best=(c,b)
        c,b=best; s.a.text(b[0],b[1],j['t'],fontsize=j['fs'],weight='bold',va='bottom'); s.done(b,j['t'],c)
        for d in s.jobs:   # 제목이 다른 그림 안에 들어가거나, 제 그림보다 다른 그림에 가까우면 문제
            if d['k']=='title' and d.get('bb') and d is not j and ov(b,d['bb'],-.3): s.bad.append(('제목이 다른 그림 위: '+j['t'],0))
        if b[1]-y0>9: s.bad.append(('제목이 제 그림에서 멂: '+j['t'],round(b[1]-y0)))
    def dim(s,j):
        w,h=s.size(j['t'],j['fs']); h*=.82; p0,p1=sorted(j['p']); q=j['q']; L=p1-p0; mid=(p0+p1)/2; C=[]
        g=.55; vert=j['v']
        def add(c,off,pen,ld=False): C.append((c,off,pen,ld))
        if w<L-.8:
            for f in (.5,.4,.6,.3,.7): add(p0+L*f,g,abs(f-.5)*4)
            for f in (.5,.35,.65): add(p0+L*f,-g-h,3+abs(f-.5)*4)
        add(p1+w/2+1.6,g,6,'e'); add(p0-w/2-1.6,g,6,'e'); add(p1+w/2+1.6,-g-h,8,'e'); add(p0-w/2-1.6,-g-h,8,'e')
        for o in (2.9,-2.9-h,5.6,-5.6-h,8.4,-8.4-h):
            for d in (0,w/2+1.2,-w/2-1.2,w+2,-w-2): add(mid+d,o,12+abs(o)+abs(d)*.3,'l')
        best=None
        for c,off,pen,ld in C:
            # 가로: (c±w/2, q+off..+h)  세로: 글자를 90도 돌려 치수선 왼쪽에 둠
            b=(c-w/2,q+off,c+w/2,q+off+h) if not vert else (q-off-h,c-w/2,q-off,c+w/2)
            lead=None
            if ld=='l':
                m=((q,mid) if vert else (mid,q)); e=((min(max(q,b[0]),b[2]),min(max(mid,b[1]),b[3])) if vert else (min(max(mid,b[0]),b[2]),min(max(q,b[1]),b[3]))); lead=(*m,*e)
            k=s.cost(b,lead)+pen
            if ld=='e':       # 옆 칸 치수선 위에 놓이면 어느 치수인지 헷갈림
                for d in s.jobs:
                    if d is not j and d['k']=='dim' and d['v']==vert and abs(d['q']-q)<2 and min(c+w/2,max(d['p']))-max(c-w/2,min(d['p']))>.3: k+=250
            if best is None or k<best[0]: best=(k,b,lead,ld,c)
            if k<1: break
        k,b,lead,ld,c=best
        cx,cy=(b[0]+b[2])/2,(b[1]+b[3])/2
        s.a.text(cx,cy,j['t'],fontsize=j['fs'],ha='center',va='center_baseline' if False else 'center',rotation=90 if vert else 0)
        if ld=='e':
            e0,e1=(p1,c+w/2) if c>mid else (c-w/2,p0); e=[[e0,e1],[q,q]]
            if vert: e=e[::-1]
            s.a.plot(*e,'k',lw=.2); s.S=np.r_[s.S,np.array([[e[0][0],e[1][0],e[0][1],e[1][1]]],float)]
        if lead is not None: s.a.plot([lead[0],lead[2]],[lead[1],lead[3]],'k',lw=.2)
        s.done(b,'치수 '+j['t'],k,lead)
    def around(s,p,off,w,h,rmax=46):
        a0=np.arctan2(off[1],off[0]); r0=np.hypot(*off); out=[]
        for i,da in enumerate((0,.25,-.25,.5,-.5,.8,-.8,1.15,-1.15,1.6,-1.6,2.1,-2.1,2.7,-2.7)):
            for r in (r0,r0*.75,r0+4,r0*.55,r0+9,r0+15,r0+22,r0+30):
                if 5<r<rmax: out.append((p[0]+r*np.cos(a0+da),p[1]+r*np.sin(a0+da),abs(da)*2+abs(r-r0)*.15))
        return out
    def note(s,j):
        w,h=s.size(j['t'],j['fs']); p=j['p']; best=None
        for x,y,pen in s.around(p,j['off'],w,h):
            r=x>=p[0]; b=(x,y-h/2,x+w,y+h/2) if r else (x-w,y-h/2,x,y+h/2); lead=(p[0],p[1],x-.5 if r else x+.5,y)
            k=s.cost(b,lead)+pen
            if best is None or k<best[0]: best=(k,b,lead)
        k,b,l=best; s.a.text(b[0],(b[1]+b[3])/2,j['t'],fontsize=j['fs'],va='center')
        s.a.annotate('',xy=l[:2],xytext=l[2:],arrowprops=dict(arrowstyle='-|>',lw=.25,mutation_scale=4,shrinkA=0,shrinkB=0,color='k')); s.done(b,j['t'],k,l)
    def weld(s,j):
        w,h=s.size(j['t'],5.4); p=j['p']; best=None; W_=5.0+w+1; col='#b03a2e'
        for x,y,pen in s.around(p,j['off'],W_,h):
            r=x>=p[0]; x0=x if r else x-W_; b=(x0,y-3.1,x0+W_,y+.4); lead=(p[0],p[1],x,y); k=s.cost(b,lead)+pen
            if best is None or k<best[0]: best=(k,b,lead,x,y,x0)
        k,b,l,x,y,x0=best; a=s.a
        a.annotate('',xy=l[:2],xytext=l[2:],arrowprops=dict(arrowstyle='-|>',lw=.35,mutation_scale=4,color=col,shrinkA=0,shrinkB=0))
        a.plot([x0,x0+W_],[y,y],color=col,lw=.35); tx=x0+1.6
        a.add_patch(Polygon([(tx,y),(tx,y-2.4),(tx+2.4,y)],closed=True,fill=False,ec=col,lw=.4)); a.text(tx+3.1,y-.5,j['t'],fontsize=5.4,color=col,va='top')
        if j['o']: a.add_patch(Circle((x,y),.9,fill=False,ec=col,lw=.4))
        s.done(b,'용접 '+j['t'],k,l)
    @staticmethod
    def near(p,l):
        a=np.array(l[:2]);d=np.array(l[2:])-a;t=np.clip((np.array(p)-a)@d/(d@d),0,1);return np.hypot(*(a+t*d-p))
    def ball(s,j):
        p=j['p']; r=j['r']; best=None
        for x,y,pen in s.around(p,j['off'],0,0):
            b=(x-r,y-r,x+r,y+r); L=np.hypot(x-p[0],y-p[1]); lead=(p[0],p[1],x-(x-p[0])/L*r,y-(y-p[1])/L*r); k=s.cost(b,lead,lw=1.2)+pen+sum(120 for o in s.jobs if o['k']=='ball' and o is not j and (s.near(o['p'],lead)<1.5 or np.hypot(o['p'][0]-x,o['p'][1]-y)<r+1))
            if best is None or k<best[0]: best=(k,x,y,lead)
        k,x,y,l=best; a=s.a
        a.plot([l[0],l[2]],[l[1],l[3]],color='k',lw=.3); a.plot(*p,'o',ms=1.3,color='k')
        a.add_patch(Circle((x,y),r,fill=True,fc='white',ec='k',lw=.6,zorder=5)); a.text(x,y,str(j['n']),ha='center',va='center',fontsize=j['fs'],zorder=6)
        s.B.append(((x,y),r)); s.L=np.r_[s.L,np.array([l],float)]
        if k>=100: s.bad.append((f"풍선 {j['n']}",round(k)))
