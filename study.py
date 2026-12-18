"""固定跨度、載重與材料，進行參數枚舉及 Pareto 分析。"""
from itertools import product
import numpy as np
import pandas as pd
from structural import bridge, solve, Section

def scan(kinds, heights, panels, diameters, thicknesses, *, span, material, P_kN, position=.5, udl_kN_m=0, self_weight=True, stress_fs=1.5, buckling_fs=2, displacement_limit_mm=60, max_cases=2500):
    axes=[list(x) for x in (kinds,heights,panels,diameters,thicknesses)]
    count=int(np.prod([len(x) for x in axes]))
    if not 0<count<=max_cases: raise ValueError("Select 1–2500 combinations")
    rows=[]
    for kind,h,n,D,t in product(*axes):
        row=dict(kind=kind,height_m=h,panels=n,diameter_mm=D,thickness_mm=t)
        try:
            section=Section.tube(D,t)
            model=bridge(kind,span,h,n,material,section,P_kN,position,udl_kN_m)
            r=solve(model,self_weight,stress_fs,buckling_fs,displacement_limit_mm=displacement_limit_mm)
            row.update(r['metrics'],status='ok')
        except (ValueError,np.linalg.LinAlgError) as e:
            row.update(feasible=False,status=str(e))
        rows.append(row)
    df=pd.DataFrame(rows)
    df['pareto']=False
    if 'mass_kg' in df:
        valid=df[df.feasible & df.mass_kg.notna()].sort_values(['mass_kg','max_displacement_mm'])
        best=np.inf
        for i,r in valid.iterrows():
            if r.max_displacement_mm<best-1e-10:
                df.loc[i,'pareto']=True; best=r.max_displacement_mm
    return df
