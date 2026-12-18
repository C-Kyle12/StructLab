"""StructLab: 二維線彈性桁架；內部單位 N, m, Pa, kg。"""
from dataclasses import dataclass
import numpy as np
import pandas as pd

@dataclass(frozen=True)
class Material:
    E: float = 200e9
    rho: float = 7850.
    fy: float = 250e6
    def __post_init__(self):
        if not all(np.isfinite(v) and v > 0 for v in (self.E,self.rho,self.fy)):
            raise ValueError("Invalid material")

@dataclass(frozen=True)
class Section:
    A: float
    I: float
    def __post_init__(self):
        if not all(np.isfinite(v) and v > 0 for v in (self.A,self.I)):
            raise ValueError("Invalid section")
    @classmethod
    def tube(cls, D_mm, t_mm):
        D,t = D_mm/1000,t_mm/1000
        if not 0 < 2*t < D: raise ValueError("Require 0 < 2t < D")
        return cls(np.pi/4*(D**2-(D-2*t)**2),np.pi/64*(D**4-(D-2*t)**4))

@dataclass
class Model:
    nodes: np.ndarray
    members: list
    fixed: list
    forces: np.ndarray
    material: Material
    section: Section
    groups: list = None

def solve(model, self_weight=False, stress_fs=1.5, buckling_fs=2., effective_k=1., displacement_limit_mm=60.):
    """組裝、求解、後處理。支承位移均假定零；桿件共用斷面。"""
    xy=np.asarray(model.nodes,dtype=float)
    if xy.ndim!=2 or xy.shape[1]!=2 or not np.isfinite(xy).all(): raise ValueError("Invalid nodes")
    n=len(xy); nd=2*n
    F=np.asarray(model.forces,dtype=float).reshape(-1).copy()
    if F.shape!=(nd,) or not np.isfinite(F).all(): raise ValueError("Invalid loads")
    if not all(np.isfinite(x) and x>0 for x in (stress_fs,buckling_fs,effective_k,displacement_limit_mm)): raise ValueError("Invalid limits")
    fixed=np.asarray(sorted(set(model.fixed)),dtype=int)
    if len(fixed)==0 or np.any(fixed<0) or np.any(fixed>=nd): raise ValueError("Invalid supports")
    free=np.setdiff1d(np.arange(nd),fixed)
    K=np.zeros((nd,nd)); cache=[]; seen=set()
    E,rho,fy=model.material.E,model.material.rho,model.material.fy
    A,I=model.section.A,model.section.I
    for i,j in model.members:
        if min(i,j)<0 or max(i,j)>=n or i==j: raise ValueError("Invalid member")
        key=tuple(sorted((i,j)))
        if key in seen: raise ValueError("Duplicate member")
        seen.add(key)
        delta=xy[j]-xy[i]; L=float(np.linalg.norm(delta))
        if L<=1e-10: raise ValueError("Zero-length member")
        c,s=delta/L; T=np.array([-c,-s,c,s]); d=[2*i,2*i+1,2*j,2*j+1]
        ke=E*A/L*np.outer(T,T)
        K[np.ix_(d,d)]+=ke
        mass=rho*A*L
        if self_weight: F[[2*i+1,2*j+1]]-=mass*9.81/2
        cache.append((i,j,L,T,d,mass))
    if not cache: raise ValueError("No members")
    u=np.zeros(nd)
    cond=1.
    if len(free):
        Kff=K[np.ix_(free,free)]
        eig=np.linalg.eigvalsh(Kff)
        if eig[-1]<=0 or eig[0]<=eig[-1]*1e-12: raise ValueError("Unstable or ill-conditioned structure")
        cond=float(eig[-1]/eig[0])
        u[free]=np.linalg.solve(Kff,F[free])
    R=K@u-F
    rows=[]
    for m,(i,j,L,T,d,mass) in enumerate(cache):
        dl=float(T@u[d]); N=E*A/L*dl; stress=N/A
        pcr=np.pi**2*E*I/(effective_k*L)**2
        rows.append(dict(member=m+1,i=i+1,j=j+1,group=model.groups[m] if model.groups else "member",
            length_m=L,extension_mm=dl*1000,force_kN=N/1000,stress_MPa=stress/1e6,mass_kg=mass,
            euler_kN=pcr/1000,stress_util=abs(stress)/(fy/stress_fs),
            buckling_util=max(0.,-N)/(pcr/buckling_fs)))
    mem=pd.DataFrame(rows)
    U=u.reshape(-1,2); RR=R.reshape(-1,2)
    nodes=pd.DataFrame(dict(node=np.arange(1,n+1),x_m=xy[:,0],y_m=xy[:,1],ux_mm=U[:,0]*1000,uy_mm=U[:,1]*1000,
        fx_kN=F[::2]/1000,fy_kN=F[1::2]/1000,rx_kN=RR[:,0]/1000,ry_kN=RR[:,1]/1000))
    disp=float(np.max(abs(U[:,1]))*1000)
    metrics=dict(mass_kg=float(mem.mass_kg.sum()),max_displacement_mm=disp,max_stress_MPa=float(abs(mem.stress_MPa).max()),
        max_tension_MPa=float(max(0,mem.stress_MPa.max())),max_compression_MPa=float(max(0,-mem.stress_MPa.min())),
        stress_util=float(mem.stress_util.max()),buckling_util=float(mem.buckling_util.max()),
        displacement_util=disp/displacement_limit_mm,condition=cond,
        residual_N=float(np.max(abs(R[free]))) if len(free) else 0.)
    metrics['feasible']=max(metrics['stress_util'],metrics['buckling_util'],metrics['displacement_util'])<=1+1e-10
    return dict(nodes=nodes,members=mem,metrics=metrics,K=K,u=u,R=R,F=F)

def bridge(kind,L,H,n,material,section,P_kN=100,position=.5,udl_kN_m=0):
    """預設橋型；載重施加於下弦節點，非節點載重按相鄰節點線性分配。"""
    if not all(np.isfinite(v) for v in (L,H,P_kN,position,udl_kN_m)) or L<=0 or H<=0 or n<2 or n%2 or not 0<=position<=1 or P_kN<0 or udl_kN_m<0:
        raise ValueError("Invalid geometry or load (use even panels >= 2)")
    if kind not in ('Pratt','Howe','Warren','Warren+'): raise ValueError("Unknown bridge type")
    step=L/n; members=[]; groups=[]
    def add(i,j,g): members.append((i,j)); groups.append(g)
    if kind in ('Pratt','Howe'):
        bottom=[(i*step,0) for i in range(n+1)]; top=[(i*step,H) for i in range(n+1)]
        xy=bottom+top; t=n+1
        for i in range(n): 
            add(i,i+1,'bottom'); add(t+i,t+i+1,'top')
            if (i<n//2)==(kind=='Pratt'): add(t+i,i+1,'diagonal')
            else: add(i,t+i+1,'diagonal')
        for i in range(n+1): add(i,t+i,'vertical')
    else:
        extra=kind=='Warren+'
        bottom=[(i*step/(2 if extra else 1),0) for i in range((2 if extra else 1)*n+1)]
        top=[((i+.5)*step,H) for i in range(n)]; xy=bottom+top; t=len(bottom)
        for i in range(t-1): add(i,i+1,'bottom')
        for i in range(n):
            z=2*i if extra else i
            add(z,t+i,'diagonal'); add(t+i,z+(2 if extra else 1),'diagonal')
            if extra: add(z+1,t+i,'vertical')
            if i<n-1: add(t+i,t+i+1,'top')
    xy=np.array(xy); F=np.zeros_like(xy)
    xs=np.array(bottom)[:,0]; x=position*L
    idx=min(np.searchsorted(xs,x,side='right')-1,len(xs)-2); idx=max(0,idx)
    q=(x-xs[idx])/(xs[idx+1]-xs[idx])
    F[idx,1]-=(1-q)*P_kN*1000; F[idx+1,1]-=q*P_kN*1000
    for i in range(len(xs)-1):
        w=(xs[i+1]-xs[i])*udl_kN_m*1000/2
        F[i:i+2,1]-=w
    return Model(xy,members,[0,1,2*(len(bottom)-1)+1],F,material,section,groups)
