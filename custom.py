"""自訂桁架：持久節點 ID、座標、支承及節點載重。"""
import numpy as np
import pandas as pd
from structural import Model

NODE_COLUMNS=["id","x_m","y_m","fix_x","fix_y","fx_kN","fy_kN"]
MEMBER_COLUMNS=["i","j"]

def to_tables(model):
    n=len(model.nodes)
    nodes=pd.DataFrame({"id":range(1,n+1),"x_m":model.nodes[:,0],"y_m":model.nodes[:,1],
        "fix_x":[2*i in model.fixed for i in range(n)],"fix_y":[2*i+1 in model.fixed for i in range(n)],
        "fx_kN":model.forces[:,0]/1000,"fy_kN":model.forces[:,1]/1000})
    members=pd.DataFrame([(i+1,j+1) for i,j in model.members],columns=MEMBER_COLUMNS)
    return nodes,members

def triangle_tables():
    return (pd.DataFrame([[1,0.,0.,True,True,0.,0.],[2,6.,0.,False,True,0.,0.],[3,3.,4.,False,False,0.,-100.]],columns=NODE_COLUMNS),
        pd.DataFrame([[1,2],[1,3],[2,3]],columns=MEMBER_COLUMNS))

def parse_id(v):
    if isinstance(v,(bool,np.bool_)): raise ValueError("IDs must be positive integers")
    try: f=float(v)
    except (ValueError,TypeError): raise ValueError("IDs must be positive integers")
    if not np.isfinite(f) or f<1 or f!=int(f): raise ValueError("IDs must be positive integers")
    return int(f)

def build_custom(nodes,members,material,section):
    if not 2<=len(nodes)<=100 or not 1<=len(members)<=400: raise ValueError("Use 2–100 nodes and 1–400 members")
    if nodes[NODE_COLUMNS].isna().any().any() or members[MEMBER_COLUMNS].isna().any().any(): raise ValueError("Complete every cell")
    ids=[parse_id(v) for v in nodes.id]
    if len(set(ids))!=len(ids): raise ValueError("Duplicate node ID")
    xy=nodes[["x_m","y_m"]].to_numpy(dtype=float)
    forces=nodes[["fx_kN","fy_kN"]].to_numpy(dtype=float)*1000
    if not np.isfinite(xy).all() or not np.isfinite(forces).all(): raise ValueError("Non-finite coordinates or loads")
    if len(np.unique(xy,axis=0))!=len(ids): raise ValueError("Duplicate node coordinates")
    ix={k:i for i,k in enumerate(ids)}
    pairs=[]
    for _,r in members.iterrows():
        a,b=parse_id(r.i),parse_id(r.j)
        if a not in ix or b not in ix: raise ValueError("Member references an unknown node ID")
        pairs.append((ix[a],ix[b]))
    if len({i for p in pairs for i in p})!=len(ids): raise ValueError("Isolated node")
    fixed=[]
    for i,r in enumerate(nodes.itertuples(index=False)):
        for j,flag in enumerate((r.fix_x,r.fix_y)):
            if not isinstance(flag,(bool,np.bool_)): raise ValueError("Support flags must be boolean")
            if flag: fixed.append(2*i+j)
    model=Model(xy,pairs,fixed,forces,material,section)
    # solver indexes are internal; IDs supplied separately for UI mapping.
    return model,ids

def editor_payload(nodes,members):
    """Convert dataframes to serialization-friendly canvas state."""
    return {"nodes":nodes[NODE_COLUMNS].to_dict("records"),"members":members[MEMBER_COLUMNS].to_dict("records")}

def editor_tables(value):
    """Validate canvas data even if temporarily unstable; solver validates mechanics."""
    if not isinstance(value,dict): raise ValueError("Invalid editor state")
    nodes=value["nodes"]; members=value["members"]
    if not isinstance(nodes,list) or not isinstance(members,list) or len(nodes)>100 or len(members)>400:
        raise ValueError("Use at most 100 nodes and 400 members")
    nr=[]; ids=set(); coords=set()
    for n in nodes:
        i=parse_id(n["id"]); xy=(float(n["x_m"]),float(n["y_m"]))
        f=(float(n["fx_kN"]),float(n["fy_kN"]))
        if i in ids or xy in coords or not np.isfinite((*xy,*f)).all():
            raise ValueError("Invalid or duplicate node")
        if not all(isinstance(n[k],bool) for k in ("fix_x","fix_y")): raise ValueError("Invalid support")
        ids.add(i); coords.add(xy)
        nr.append([i,*xy,n["fix_x"],n["fix_y"],*f])
    mr=[]; edges=set()
    for m in members:
        i,j=parse_id(m["i"]),parse_id(m["j"]); e=tuple(sorted((i,j)))
        if i==j or i not in ids or j not in ids or e in edges: raise ValueError("Invalid or duplicate member")
        edges.add(e); mr.append([i,j])
    return pd.DataFrame(nr,columns=NODE_COLUMNS),pd.DataFrame(mr,columns=MEMBER_COLUMNS)
