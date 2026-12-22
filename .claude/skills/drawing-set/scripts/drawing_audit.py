"""도면 자동 점검: 글겹침, 글 위를 지나는 선, 틀 밖, 치수 값 = 모델 길이.
쓰는 법: 쪽을 저장할 때 drawing_audit.check(sheet)를 부르고 끝에 report()를 부른다. 그림 좌표 단위는 mm (A3 가로, matplotlib).
sheet: fig, ax, page=(쪽, 전체) 를 가진 물체. 치수선은 그릴 때 dim(), on_model()로 모델 값과 맞춰 본다."""
import re, numpy as np
from matplotlib.text import Text, Annotation
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, FancyArrowPatch
FOUND=[]
def _num(t):
    m=re.search(r'\d+(?:\.\d+)?',t.replace('Ø','')); return float(m.group()) if m else None
def dim(sheet_len,text,ks,page,tol=0.06):
    """치수선 길이 / 척도 = 적힌 숫자인지 확인"""
    v=_num(text)
    if v is None or not ks: return
    e=min(abs(sheet_len/k-v) for k in ks)
    if e>tol: FOUND.append((page,'치수 불일치',f'{text} ↔ 모델 '+' / '.join('%.2f'%(sheet_len/k) for k in ks)))
def on_model(c,coords,what,page,tol=0.06):
    if len(coords) and np.min(np.abs(np.asarray(coords)-c))>tol: FOUND.append((page,'모델에 없는 점',f'{what} (차이 {np.min(np.abs(np.asarray(coords)-c)):.2f})'))
def _seg_box(p,q,b):
    x0,y0,x1,y1=b; d=q-p; t0,t1=0.,1.
    for a,lo,hi in ((0,x0,x1),(1,y0,y1)):
        if abs(d[a])<1e-12:
            if p[a]<lo or p[a]>hi: return False
        else:
            u,v=sorted(((lo-p[a])/d[a],(hi-p[a])/d[a])); t0=max(t0,u); t1=min(t1,v)
            if t0>t1: return False
    return True
def check(sheet,frame=(10,10,410,287),title=(225,10,410,44)):
    f=sheet.fig; a=sheet.ax; f.canvas.draw(); r=f.canvas.get_renderer(); inv=a.transData.inverted(); pg=sheet.page[0]
    T=[]
    for t in a.texts:
        s=t.get_text().strip()
        if not s: continue
        bb=Text.get_window_extent(t,r); (x0,y0),(x1,y1)=inv.transform([(bb.x0,bb.y0),(bb.x1,bb.y1)])
        h=y1-y0; w=x1-x0
        m=0.16*(h if w>=h else w)
        T.append((s,(x0+(0.15 if w>=h else m),y0+(m if w>=h else 0.15),x1-(0.15 if w>=h else m),y1-(m if w>=h else 0.15)),t))
    for s,b,t in T:
        if b[0]<frame[0]+.5 or b[1]<frame[1]+.5 or b[2]>frame[2]-.5 or b[3]>frame[3]-.5: FOUND.append((pg,'틀 밖 글자',s))
    for i in range(len(T)):
        for j in range(i+1,len(T)):
            A,B=T[i][1],T[j][1]
            if min(A[2],B[2])-max(A[0],B[0])>0 and min(A[3],B[3])-max(A[1],B[1])>0: FOUND.append((pg,'글자끼리 겹침',f'{T[i][0]} × {T[j][0]}'))
    balls=[(p.center,p.radius) for p in a.patches if isinstance(p,Circle) and p.get_zorder()==5]
    def inball(b): 
        c=((b[0]+b[2])/2,(b[1]+b[3])/2); return any(np.hypot(c[0]-q[0],c[1]-q[1])<rr*.7 for q,rr in balls)
    for i,(c,rr) in enumerate(balls):
        for c2,r2 in balls[i+1:]:
            if np.hypot(c[0]-c2[0],c[1]-c2[1])<rr+r2-.1: FOUND.append((pg,'풍선끼리 겹침',f'{c}'))
        for s,b,t in T:
            if inball(b): continue
            dx=max(b[0]-c[0],0,c[0]-b[2]); dy=max(b[1]-c[1],0,c[1]-b[3])
            if np.hypot(dx,dy)<rr: FOUND.append((pg,'풍선이 글자를 덮음',s))
        if c[0]>title[0] and c[1]<title[3]+rr: FOUND.append((pg,'풍선이 표제란 위',str(c)))
    for p in a.patches:      # 해칭이 틀·표제란으로 새는지
        if p.get_hatch():
            q=p.get_path().vertices if not hasattr(p,'get_xy') else np.asarray(p.get_xy()); 
            if q[:,0].min()<frame[0] or q[:,0].max()>frame[2] or q[:,1].min()<28 or q[:,1].max()>frame[3]: FOUND.append((pg,'해칭이 밖으로 나감','')); break
    segs=[]
    for l in a.lines:
        if l.get_marker() not in (None,'None','') : continue
        q=np.asarray(l.get_xydata(),float)
        for p1,p2 in zip(q[:-1],q[1:]):
            if np.isfinite(p1).all() and np.isfinite(p2).all(): segs.append((p1,p2))
    for t in a.texts:
        if isinstance(t,Annotation) and t.arrow_patch is not None and not t.get_text(): segs.append((np.array(t.xy,float),np.array(t.xyann,float)))
    if segs:
        P=np.array([s[0] for s in segs]); Q=np.array([s[1] for s in segs]); lo=np.minimum(P,Q); hi=np.maximum(P,Q)
        for s,b,t in T:
            if inball(b): continue
            c=(lo[:,0]<b[2])&(hi[:,0]>b[0])&(lo[:,1]<b[3])&(hi[:,1]>b[1])
            if any(_seg_box(P[i],Q[i],b) for i in np.where(c)[0]): FOUND.append((pg,'선이 글자를 지남',s))
def report():
    import collections
    c=collections.Counter(x[1] for x in FOUND)
    for x in FOUND: print('  쪽%s %s: %s'%x)
    print('점검 결과:',dict(c) if c else '문제 0건'); return len(FOUND)
