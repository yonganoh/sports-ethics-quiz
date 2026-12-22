"""풍선이 가리키는 점을 그 부품이 실제로 보이는 점으로 맞춘다 (OCP / CadQuery 형상).
보는 방향으로 빛을 쏘아 처음 닿는 부품이 풍선 번호의 부품인지 확인한다. 단면도는 자른 면 위의 점만 인정한다.
v: view(보기 이름), k(척도), shapes(그림에 쓴 형상 목록), 단면이면 cut=(축 0~2, 좌표)
axes(보기 이름) -> (보는 쪽 단위벡터, 종이 가로축, 종이 세로축) 을 직접 넣는다.
쓰는 법: P2 = seen(v, [부품 형상…], P, '이름', page=쪽)"""
import numpy as np, cadquery as cq
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
axes=None   # 쓰는 쪽에서 balloon_target.axes = 함수
# ---- 풍선이 가리키는 점: 그 부품이 실제로 보이는 점으로 맞춘다 ----
from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector
from OCP.gp import gp_Lin,gp_Pnt,gp_Dir
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_IN,TopAbs_ON
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
def _bb3(s):
    b=Bnd_Box(); BRepBndLib.Add_s(s,b); return np.array(b.Get()) if not b.IsVoid() else None
def _first(v,P):
    d,x,y=axes(v.view); P=np.asarray(P,float); q=np.array([P@x,P@y]); best=None
    if not hasattr(v,'_c'):
        v._c=[]
        for s in v.shapes:
            b=_bb3(s)
            if b is None: continue
            C=np.array([[b[i],b[j],b[k]] for i in (0,3) for j in (1,4) for k in (2,5)]); uv=np.c_[C@x,C@y]; it=IntCurvesFace_ShapeIntersector(); it.Load(s,1e-4); v._c.append((uv.min(0),uv.max(0),it))
    o=P+d*6000; ln=gp_Lin(gp_Pnt(*o),gp_Dir(*(-d)))
    for lo,hi,it in v._c:
        if (q<lo-.01).any() or (q>hi+.01).any(): continue
        it.PerformNearest(ln,0,12000)
        if it.IsDone() and it.NbPnt()>0:
            w=it.WParameter(1)
            if best is None or w<best[0]: p=it.Pnt(1); best=(w,(p.X(),p.Y(),p.Z()))
    return best and best[1]
def _hit(v,P):
    h=_first(v,P); c=getattr(v,'cut',None)
    return h if h and (c is None or abs(h[c[0]]-c[1])<.05) else None
def _on(p,S):
    for s,b in S:
        if (np.array(p)<b[:3]-.1).any() or (np.array(p)>b[3:]+.1).any(): continue
        for so in cq.Shape(s).Solids():
            if BRepClass3d_SolidClassifier(so.wrapped,gp_Pnt(*map(float,p)),.05).State() in (TopAbs_IN,TopAbs_ON): return True
    return False
def seen(v,parts,P,what,page=0):
    S=[(s,_bb3(s)) for s in parts]; h=_hit(v,P); X=axes(v.view)
    if h and _on(h,S) and all((lambda g:g and _on(g,S))(_hit(v,np.asarray(P,float)+(X[1]*i+X[2]*j_)*1.3/v.k)) for i,j_ in ((1,0),(-1,0),(0,1),(0,-1))): return P
    C=[]
    for q in v.shapes:                      # 그림에 쓴 형상(잘린 것 포함)의 면에서 고르게 뽑음
        b=_bb3(q)
        if b is None or not any((b[:3]<=c[3:]+.1).all() and (b[3:]>=c[:3]-.1).all() for _,c in S): continue
        vs,fs=cq.Shape(q).tessellate(.5,.5)
        if not fs: continue
        V=np.array([(p.x,p.y,p.z) for p in vs]); T=V[np.array(fs)]
        if not (_on(T[0][0],S) and _on(T[len(T)//2][1],S)): continue
        D=axes(v.view)[0]; L=np.max(np.linalg.norm(T-np.roll(T,1,1),axis=2),1)
        for t,l in zip(T,L):
            nn=np.cross(t[1]-t[0],t[2]-t[0])
            if abs(nn@D)<1e-6: continue
            if getattr(v,'cut',None) and abs(t[:,v.cut[0]]-v.cut[1]).max()>.05: continue
            n=int(np.clip(l*v.k/2.2,2,26))
            for i in range(n):
                for j in range(n-i): w=np.array([i+1/3,j+1/3,n-i-j-2/3])/n; C.append((0,w@t))
    d,x,y=axes(v.view); P=np.asarray(P,float)
    C=sorted(C,key=lambda c:np.hypot((c[1]-P)@x,(c[1]-P)@y))[:2500]
    for mg,(ar,c) in ((m_,c_) for m_ in (1.3,.6,.25) for c_ in C):
        h=_hit(v,c)
        if h and _on(h,S) and np.linalg.norm(np.array(h)-c)<.5:
            # 가장자리에서 조금 안쪽인지 (둘레 4점도 같은 부품)
            if all((lambda g:g and _on(g,S))(_hit(v,c+(x*i+y*j_)*mg/v.k)) for i,j_ in ((1,0),(-1,0),(0,1),(0,-1))): return c
    for ar,c in C:
        h=_hit(v,c)
        if h and _on(h,S) and np.linalg.norm(np.array(h)-c)<.5: return c
    import drawing_audit; drawing_audit.FOUND.append((page,'풍선 대상이 안 보임',what)); return P
