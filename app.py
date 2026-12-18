"""Streamlit 教育性結構分析平台。"""
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import numpy as np
import pandas as pd
from functools import partial
from structural import Material,Section,bridge,solve,Model
from study import scan, moving_load
from custom import triangle_tables, to_tables, build_custom
st.set_page_config(page_title="StructLab",layout="wide",page_icon="🏗️")
number_input=partial(st.number_input,persist_state="session")
slider=partial(st.slider,persist_state="session")
selectbox=partial(st.selectbox,persist_state="session")
multiselect=partial(st.multiselect,persist_state="session")
checkbox=partial(st.checkbox,persist_state="session")
st.markdown("""<style>
.block-container {padding-top:2rem; max-width:1500px}
[data-testid="stMetric"] {border:1px solid #cbd5e1; border-radius:12px; padding:14px}
h1,h2,h3 {letter-spacing:-0.025em}
</style>""", unsafe_allow_html=True)
def remember_page():
    st.session_state["_page_to_restore"]=st.session_state.get("page","home")
lang=st.sidebar.radio("語言 / Language",["繁體中文","English"],key="lang",on_change=remember_page)
zh=lang=="繁體中文"
def tr(a,b): return a if zh else b
theme=st.sidebar.radio(tr("外觀","Appearance"),["light","dark"],format_func=lambda x: tr("淺色","Light") if x=="light" else tr("深色","Dark"),horizontal=True,key="theme")
def plot_chart(fig,**kwargs):
    dark=theme=="dark"
    fig.update_layout(template="plotly_dark" if dark else "plotly_white",
                      paper_bgcolor="#111827" if dark else "#ffffff",
                      plot_bgcolor="#1e293b" if dark else "#ffffff",
                      font_color="#e2e8f0" if dark else "#0f172a")
    return st.plotly_chart(fig,theme=None,**kwargs)
if theme=="dark":
    st.markdown("""<style>
    [data-testid="stApp"], [data-testid="stAppViewContainer"], [data-testid="stHeader"] {background:#111827 !important}
    [data-testid="stSidebar"], [data-testid="stSidebarContent"] {background:#1e293b !important}
    [data-testid="stApp"] {color:#e2e8f0; --text-color:#e2e8f0}
    [data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"], [data-testid="stCaptionContainer"],
    [data-testid="stMetric"], h1,h2,h3 {color:#e2e8f0 !important}
    [data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="textarea"] {background:#e2e8f0 !important;color:#0f172a !important}
    [data-baseweb="select"] *, [data-testid="stNumberInput"] input,
    [data-testid="stButton"] button, [data-testid="stButton"] button *,
    [data-testid="stDownloadButton"] button, [data-testid="stDownloadButton"] button * {color:#0f172a !important}
    [data-testid="stNumberInput"] input { -webkit-text-fill-color:#0f172a !important}
    [data-testid="stButton"] button, [data-testid="stDownloadButton"] button {background:#e2e8f0 !important}
    [data-testid="stMetric"] {border-color:#475569 !important}
    </style>""",unsafe_allow_html=True)
column_zh = {
    "member":"桿件", "i":"起點", "j":"終點", "group":"類別", "length_m":"長度 (m)",
    "extension_mm":"伸長量 (mm)", "force_kN":"軸力 (kN)", "stress_MPa":"應力 (MPa)",
    "mass_kg":"質量 (kg)", "euler_kN":"Euler 臨界力 (kN)", "stress_util":"應力使用率",
    "buckling_util":"挫屈使用率", "node":"節點", "x_m":"x (m)", "y_m":"y (m)",
    "ux_mm":"水平位移 (mm)", "uy_mm":"垂直位移 (mm)", "fx_kN":"水平載重 (kN)",
    "fy_kN":"垂直載重 (kN)", "rx_kN":"水平反力 (kN)", "ry_kN":"垂直反力 (kN)",
    "kind":"橋型", "height_m":"橋高 (m)", "panels":"節間", "diameter_mm":"外徑 (mm)",
    "thickness_mm":"管厚 (mm)", "max_displacement_mm":"最大垂直位移 (mm)",
    "max_stress_MPa":"最大絕對應力 (MPa)", "feasible":"符合限制", "pareto":"Pareto 解",
    "status":"狀態", "condition":"條件數", "residual_N":"殘差 (N)",
    "max_tension_MPa":"最大拉應力 (MPa)", "max_compression_MPa":"最大壓應力 (MPa)",
    "displacement_util":"位移使用率", "position_m":"載重位置 (m)", "min_force_kN":"最小軸力 (kN)", "max_force_kN":"最大軸力 (kN)", "min_at_m":"最小值位置 (m)", "max_at_m":"最大值位置 (m)"
}
def display_table(df):
    out=df.copy()
    if zh:
        if "group" in out:
            out["group"]=out["group"].replace({"top":"上弦","bottom":"下弦","vertical":"豎桿","diagonal":"斜桿","member":"自訂桿件"})
        if "status" in out:
            out["status"]=out["status"].replace({"ok":"成功"})
        out=out.rename(columns=column_zh)
    return out
pages={"home":("首頁","Home"),"analysis":("結構分析","Analysis"),"study":("參數研究","Parametric study"),"opt":("設計最佳化","Optimization"),"custom":("自訂桁架","Custom truss"),"moving":("移動載重","Moving load"),"theory":("理論與驗證","Theory & validation")}
if "_page_to_restore" in st.session_state:
    st.session_state["page"]=st.session_state.pop("_page_to_restore")
page=st.sidebar.radio(tr("功能","Navigation"),list(pages),format_func=lambda x:tr(*pages[x]),key="page")
if st.session_state.get("_last_page")=="custom" and (page!="custom" or st.session_state.get("_last_lang")!=lang):
    if "custom_snapshot_nodes" in st.session_state:
        st.session_state.custom_nodes=st.session_state.custom_snapshot_nodes.copy()
        st.session_state.custom_members=st.session_state.custom_snapshot_members.copy()
        st.session_state.custom_rev+=1
st.session_state._last_page=page
st.session_state._last_lang=lang
st.title("StructLab")
st.caption(tr("二維桁架分析與設計最佳化","2D truss analysis and design optimization"))
st.info(tr("教育及概念設計用途。本工具為理想化線彈性模型，非工程規範檢核，不可用於實際結構安全認證。","Educational and conceptual design only. Idealized linear elastic model, not a code compliance or structural safety certification tool."))
kinds=["Pratt","Howe","Warren","Warren+"]
def setting(moving=False):
    with st.sidebar:
        st.subheader(tr("共同設定","Shared settings"))
        L=number_input(tr("跨度 (m)","Span (m)"),10.,60.,30.,key="span")
        E=number_input(tr("彈性模數 (GPa)","Young's modulus (GPa)"),10.,300.,200.,key="E")
        rho=number_input(tr("密度 (kg/m³)","Density (kg/m³)"),500.,15000.,7850.,key="rho")
        fy=number_input(tr("降伏強度 (MPa)","Yield strength (MPa)"),10.,1000.,250.,key="fy")
        P=number_input(tr("集中載重 (kN)","Point load (kN)"),0.,1000.,100.,key="P")
        pos=.5 if moving else slider(tr("載重位置 (% 跨度)","Load position (% span)"),0,100,50,key="position")/100
        udl=number_input(tr("等效均布載重 (kN/m)","Equivalent UDL (kN/m)"),0.,100.,0.,key="udl")
        sw=checkbox(tr("納入桿件自重","Include member self-weight"),True,key="sw")
        sf=number_input(tr("應力安全係數","Stress safety factor"),1.,5.,1.5,key="sf")
        bf=number_input(tr("Euler 挫屈安全係數","Euler buckling safety factor"),1.,5.,2.,key="bf")
        ratio=selectbox(tr("容許垂直位移 L/n","Vertical deflection limit L/n"),[200,360,500,800],index=2,key="ratio")
    return L,Material(E*1e9,rho,fy*1e6),P,pos,udl,sw,sf,bf,L*1000/ratio

def draw(model,r,mode,scale,labels=False,node_ids=None):
    fig=go.Figure()
    xy=model.nodes
    u=r['u'].reshape(-1,2)
    seen=set()
    for (i,j),(_,m) in zip(model.members,r['members'].iterrows()):
        if mode=='force':
            value=m.force_kN
            name,color=(tr("拉力","Tension"),'#2563eb') if value>1e-6 else (tr("壓力","Compression"),'#dc2626') if value< -1e-6 else (tr("零力","Zero"),'#888888')
        elif mode=='util':
            value=max(m.stress_util,m.buckling_util)
            name,color=(tr("超過限制","Above limit"),'#dc2626') if value>1 else (tr("限制內","Within limit"),'#0d9488')
        else: name,color=tr("原始結構","Original"),'#94a3b8'
        fig.add_trace(go.Scatter(x=xy[[i,j],0],y=xy[[i,j],1],mode="lines",line=dict(color=color,width=3,dash="dot" if mode=="def" else "solid"),name=name,showlegend=name not in seen,
          hovertemplate=f"{tr('桿件','Member')} {int(m.member)}<br>N={m.force_kN:.3f} kN<br>σ={m.stress_MPa:.3f} MPa<br>Uσ={m.stress_util:.3f}<br>Ub={m.buckling_util:.3f}<extra></extra>"))
        seen.add(name)
        if labels:
            midpoint=(xy[i]+xy[j])/2
            fig.add_annotation(x=midpoint[0],y=midpoint[1],text=str(int(m.member)),showarrow=False,
                               font=dict(size=9),bgcolor="rgba(148,163,184,0.18)")
        if mode=='def':
            d=xy+scale*u
            fig.add_trace(go.Scatter(x=d[[i,j],0],y=d[[i,j],1],mode="lines",line=dict(color="#2563eb",width=3),name=tr("放大變形","Scaled deformation"),showlegend=i==model.members[0][0] and j==model.members[0][1],hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=xy[:,0],y=xy[:,1],mode="markers+text",text=[str(v) for v in (node_ids if node_ids is not None else range(1,len(xy)+1))],textposition="top center",marker=dict(color="#64748b",size=6),showlegend=False,hovertemplate="%{text}<extra></extra>"))
    for idx in sorted(set(d//2 for d in model.fixed)):
        fig.add_annotation(x=xy[idx,0],y=xy[idx,1],text=("x,y" if 2*idx in model.fixed and 2*idx+1 in model.fixed else "x" if 2*idx in model.fixed else "y") if node_ids is not None else ("▲" if 2*idx in model.fixed else "△"),showarrow=False,yshift=-12,font=dict(size=19,color="#64748b"))
    for idx,(fx,fy) in enumerate(model.forces.reshape(-1,2)):
        if abs(fx)>1e-6:
            fig.add_annotation(x=xy[idx,0],y=xy[idx,1],ax=-45*np.sign(fx),ay=0,showarrow=True,arrowhead=2,arrowcolor="#ea580c",text=f"Fx={fx/1000:.1f} kN",font=dict(size=10,color="#ea580c"))
        if abs(fy)>1e-6:
            fig.add_annotation(x=xy[idx,0],y=xy[idx,1],ax=0,ay=-30 if fy<0 else 30,showarrow=True,arrowhead=2,arrowcolor="#ea580c",text=f"{fy/1000:.1f} kN",font=dict(size=10,color="#ea580c"))
    for idx in sorted(set(d//2 for d in model.fixed)):
        for axis,force in enumerate(r['R'].reshape(-1,2)[idx]):
            if abs(force)>1e-5:
                fig.add_annotation(x=xy[idx,0],y=xy[idx,1],ax=-45*np.sign(force) if axis==0 else 0,ay=45*np.sign(force) if axis==1 else 0,showarrow=True,arrowhead=2,arrowcolor="#059669",text=f"R{'x' if axis==0 else 'y'}={force/1000:.1f} kN",font=dict(size=10,color="#059669"))
    span=float(np.ptp(xy[:,0])); height=float(np.ptp(xy[:,1]))
    fig.add_annotation(x=float(xy[:,0].min())+span/2,y=float(xy[:,1].min())-max(height,span*.1)*.42,text=f"L = {span:g} m",showarrow=False)
    fig.add_annotation(x=float(xy[:,0].max())+span*.02,y=float(xy[:,1].min())+height/2,text=f"H = {height:g} m",showarrow=False)
    fig.update_yaxes(scaleanchor="x",scaleratio=1,title="y (m)")
    fig.update_xaxes(title="x (m)")
    fig.update_layout(height=470,margin=dict(l=15,r=15,t=20,b=15),legend=dict(orientation="h"))
    return fig

def show(model,result,node_ids=None):
    m=result['metrics']; cols=st.columns(4)
    for c,label,v in zip(cols,[tr("桿件質量","Member mass"),tr("最大垂直位移","Max vertical displacement"),tr("最大絕對應力","Max absolute stress"),tr("最大挫屈使用率","Max Euler utilization")],[f"{m['mass_kg']/1000:.2f} t",f"{m['max_displacement_mm']:.2f} mm",f"{m['max_stress_MPa']:.2f} MPa",f"{m['buckling_util']:.2f}"]): c.metric(label,v)
    (st.success if m['feasible'] else st.warning)(tr("符合所設定的簡化限制","Meets selected simplified limits") if m['feasible'] else tr("超過至少一項所設定的限制","Exceeds at least one selected limit"))
    mode=st.radio(tr("結構圖","View"),["force","def","util"],format_func=lambda m:{"force":tr("軸力","Axial force"),"def":tr("變形","Deformation"),"util":tr("使用率","Utilization")}[m],horizontal=True,key="mode")
    scale=slider(tr("變形放大倍率","Deformation scale"),1,200,50,key="scale") if mode=='def' else 1
    labels=checkbox(tr("顯示桿件編號","Show member IDs"),value=True,key="member_labels")
    plot_chart(draw(model,result,mode,scale,labels,node_ids),width='stretch')
    st.caption(tr("橘色箭頭為外部節點載重，不含自重箭頭；若啟用自重，反力及結果已包含自重。","Orange arrows show external nodal loads only; reactions and results include self-weight when enabled."))
    if node_ids is not None: st.caption(tr("節點下方 x／y 標記代表固定的平移方向。","x/y beneath nodes marks restrained translational directions."))
    for title,key in [(tr("桿件結果","Member results"),"members"),(tr("節點與反力","Nodes and reactions"),"nodes")]:
        st.subheader(title)
        table=result[key].copy()
        if node_ids is not None:
            mapping=dict(enumerate(node_ids,1))
            for col in ("node","i","j"):
                if col in table: table[col]=table[col].map(mapping)
        st.dataframe(display_table(table).round(4),hide_index=True,width='stretch')
        st.download_button(tr("下載 CSV","Download CSV"),table.to_csv(index=False).encode('utf-8-sig'),file_name=f"{key}.csv",key=f"download_{key}")

if page=="home":
    st.header(tr("從單一結構到大量設計比較","From one structure to many designs"))
    st.markdown(tr("StructLab 使用直接勁度法求解二維桁架，透過參數枚舉產生模擬資料，分析材料用量、應力及變形的關係。請從左側選擇功能。","StructLab solves planar trusses using the direct stiffness method and generates numerical datasets to compare material use, stress and displacement. Choose a module in the sidebar."))
    m=bridge("Pratt",30,5,6,Material(),Section.tube(250,12),100)
    plot_chart(draw(m,solve(m,True),"force",1),width='stretch')
    st.caption(tr("橘色為外部節點載重；綠色為支承反力（含桿件自重）。","Orange: external nodal loads; green: reactions (including member self-weight)."))
elif page in ("analysis","study","opt"):
    L,mat,P,pos,udl,sw,sf,bf,limit=setting()
    if page=="analysis":
        st.header(tr("結構分析","Structural analysis"))
        a,b,c,d,e=st.columns(5)
        kind=a.selectbox(tr("橋型","Type"),kinds,key="kind")
        H=b.number_input(tr("橋高 (m)","Height (m)"),1.,15.,5.,key="height")
        n=c.selectbox(tr("節間","Panels"),[4,6,8,10,12],index=1,key="panels")
        D=d.number_input(tr("圓管外徑 (mm)","Tube diameter (mm)"),50.,600.,250.,key="D")
        t=e.number_input(tr("管厚 (mm)","Wall (mm)"),2.,30.,12.,key="t")
        try:
            m=bridge(kind,L,H,n,mat,Section.tube(D,t),P,pos,udl)
            show(m,solve(m,sw,sf,bf,displacement_limit_mm=limit))
        except (ValueError,np.linalg.LinAlgError) as err: st.error(tr("無效模型或分析失敗：","Invalid model or analysis failed: ")+str(err))
    else:
        st.header(tr("參數研究","Parametric study") if page=="study" else tr("設計最佳化","Design optimization"))
        a,b,c,d,e=st.columns(5)
        ks=a.multiselect(tr("橋型","Types"),kinds,default=kinds,key="s_kinds")
        hs=b.multiselect(tr("橋高 (m)","Height (m)"),list(range(2,13)),default=[3,4,5,6,7],key="s_h")
        ns=c.multiselect(tr("節間","Panels"),[4,6,8,10,12],default=[4,6,8],key="s_n")
        ds=d.multiselect(tr("外徑 (mm)","Diameter (mm)"),[100,150,180,200,220,250,280,300,350,400],default=[180,220,250,300,350],key="s_d")
        ts=e.multiselect(tr("管厚 (mm)","Wall (mm)"),[4,6,8,10,12,15,20],default=[8,12],key="s_t")
        count=len(ks)*len(hs)*len(ns)*len(ds)*len(ts)
        st.caption(f"{tr('候選方案','Candidates')}: {count:,}")
        signature=(tuple(ks),tuple(hs),tuple(ns),tuple(ds),tuple(ts),L,mat,P,pos,udl,sw,sf,bf,limit)
        if st.button(tr("執行分析","Run analysis"),disabled=not 0<count<=2500,key="run"):
            with st.spinner(tr("正在求解候選方案…","Solving candidates…")):
                st.session_state.results=scan(ks,hs,ns,ds,ts,span=L,material=mat,P_kN=P,position=pos,udl_kN_m=udl,self_weight=sw,stress_fs=sf,buckling_fs=bf,displacement_limit_mm=limit)
                st.session_state.signature=signature
        if st.session_state.get('signature')!=signature:
            st.caption(tr("設定改變後須重新執行分析。","Run analysis after settings change."))
        elif 'results' in st.session_state:
            df=st.session_state.results; valid=df[df.status=='ok']; feasible=valid[valid.feasible]; front=valid[valid.pareto].sort_values('mass_kg') if not valid.empty else valid
            a,b,c=st.columns(3); a.metric(tr("已求解","Solved"),len(valid)); b.metric(tr("可行方案","Feasible"),len(feasible)); c.metric("Pareto",len(front))
            if not valid.empty:
                labels={"mass_kg":tr("桿件質量 (kg)","Member mass (kg)"),"max_displacement_mm":tr("最大垂直位移 (mm)","Max vertical displacement (mm)"),"height_m":tr("橋高 (m)","Height (m)"),"kind":tr("橋型","Type"),"max_stress_MPa":tr("最大應力 (MPa)","Max stress (MPa)"),"feasible":tr("符合限制","Feasible")}
                if page=="study":
                    plot_chart(px.box(valid,x="kind",y="max_displacement_mm",color="kind",labels=labels),width='stretch')
                    plot_chart(px.scatter(valid,x="height_m",y="max_displacement_mm",color="kind",hover_data=["panels","diameter_mm","thickness_mm"],labels=labels),width='stretch')
                    corr=valid[["height_m","panels","diameter_mm","thickness_mm","mass_kg","max_displacement_mm","max_stress_MPa","buckling_util"]].corr(method="spearman")
                    st.subheader(tr("Spearman 等級相關係數（模擬資料）","Spearman rank correlation (simulation data)"))
                    plot_chart(px.imshow(corr, zmin=-1,zmax=1,color_continuous_scale="RdBu_r",aspect="auto"),width='stretch')
                    st.dataframe(corr.style.format("{:.3f}"),width='stretch')
                    sensitivity=corr["max_displacement_mm"].loc[["height_m","panels","diameter_mm","thickness_mm"]].dropna().sort_values()
                    st.subheader(tr("位移敏感度","Displacement sensitivity"))
                    plot_chart(px.bar(x=sensitivity.values,y=sensitivity.index,orientation="h",labels={"x":"Spearman ρ","y":tr("參數","Parameter")}),width='stretch')
                    st.caption(tr("相關係數不是因果關係；不同橋型及其他變數可能影響結果。","Correlation is not causation; other variables and truss types may confound results."))
                else:
                    yes,no=tr("符合限制","Feasible"),tr("不符合限制","Infeasible")
                    plot=valid.assign(status_label=valid.feasible.map({True:yes,False:no}))
                    fig=px.scatter(plot,x="mass_kg",y="max_displacement_mm",color="status_label",color_discrete_map={yes:"#2563eb",no:"#94a3b8"},hover_data=["kind","height_m","panels","diameter_mm","thickness_mm"],labels={**labels,"status_label":tr("限制檢核","Constraints")})
                    fig.add_hline(y=limit,line_dash="dash",line_color="#ef4444")
                    if len(front): fig.add_trace(go.Scatter(x=front.mass_kg,y=front.max_displacement_mm,mode="lines+markers",name="Pareto",line=dict(color="#0d9488",width=3)))
                    plot_chart(fig,width='stretch')
                    if len(feasible):
                        best=feasible.sort_values(["mass_kg","max_displacement_mm"]).iloc[0]
                        st.success(tr("最輕可行方案","Lightest feasible design")+f": {best.kind}, H={best.height_m} m, n={best.panels}, D={best.diameter_mm} mm, t={best.thickness_mm} mm, {best.mass_kg/1000:.3f} t")
                        try:
                            bk=st.session_state.get("kind","Pratt"); bh=st.session_state.get("height",5.); bn=st.session_state.get("panels",6); bd=st.session_state.get("D",250.); bt=st.session_state.get("t",12.)
                            baseline=bridge(bk,L,bh,bn,mat,Section.tube(bd,bt),P,pos,udl)
                            base=solve(baseline,sw,sf,bf,displacement_limit_mm=limit)['metrics']
                            st.subheader(tr("與原始分析設計比較","Comparison with analysis design"))
                            st.caption(f"{tr('原始設計','Original')}: {bk}, H={bh:g} m, n={bn}, D={bd:g} mm, t={bt:g} mm")
                            st.dataframe(pd.DataFrame({tr("指標","Metric"):[tr("質量 (kg)","Mass (kg)"),tr("最大垂直位移 (mm)","Max vertical displacement (mm)"),tr("最大絕對應力 (MPa)","Max stress (MPa)"),tr("挫屈使用率","Euler utilization")],tr("原始設計","Original"):[base['mass_kg'],base['max_displacement_mm'],base['max_stress_MPa'],base['buckling_util']],tr("最輕可行方案","Lightest feasible"):[best.mass_kg,best.max_displacement_mm,best.max_stress_MPa,best.buckling_util]}).round(3),hide_index=True)
                            st.metric(tr("桿件質量減少率","Member mass reduction"),f"{(1-best.mass_kg/base['mass_kg'])*100:.2f}%")
                        except (ValueError,np.linalg.LinAlgError) as err:
                            st.warning(tr("原始設計無效，仍可查看最佳化結果：","Invalid original design; optimization results remain available: ")+str(err))
                        if checkbox(tr("查看最佳方案完整分析","Inspect best design"),key="inspect"):
                            model=bridge(best.kind,L,best.height_m,int(best.panels),mat,Section.tube(best.diameter_mm,best.thickness_mm),P,pos,udl)
                            show(model,solve(model,sw,sf,bf,displacement_limit_mm=limit))
                    else: st.warning(tr("沒有可行方案，請擴大搜尋範圍。","No feasible design; expand the search range."))
            st.dataframe(display_table(df).round(4),hide_index=True,width='stretch')
            st.download_button(tr("下載完整模擬資料","Download simulations"),df.to_csv(index=False).encode("utf-8-sig"),"structlab_simulations.csv",key="download_study")
elif page=="custom":
    st.header(tr("自訂桁架建模","Build your own truss"))
    st.caption(tr("以座標建立節點、勾選支承自由度，並指定連接桿件。表格可新增或刪除列；每次編輯後重新求解。","Create nodes by coordinates, restrain DOFs and connect members. Add or delete table rows; edits trigger a new analysis."))
    with st.sidebar:
        st.subheader(tr("材料與共用斷面","Material and shared section"))
        E=number_input(tr("彈性模數 (GPa)","Young's modulus (GPa)"),10.,300.,200.,key="c_E")
        rho=number_input(tr("密度 (kg/m³)","Density (kg/m³)"),500.,15000.,7850.,key="c_rho")
        fy=number_input(tr("降伏強度 (MPa)","Yield strength (MPa)"),10.,1000.,250.,key="c_fy")
        D=number_input(tr("圓管外徑 (mm)","Tube diameter (mm)"),50.,600.,250.,key="c_D")
        t=number_input(tr("管厚 (mm)","Wall (mm)"),2.,30.,12.,key="c_t")
        sw=checkbox(tr("納入桿件自重","Include member self-weight"),False,key="c_sw")
        sf=number_input(tr("應力安全係數","Stress safety factor"),1.,5.,1.5,key="c_sf")
        bf=number_input(tr("Euler 挫屈安全係數","Euler buckling safety factor"),1.,5.,2.,key="c_bf")
        limit=number_input(tr("容許垂直位移 (mm)","Vertical displacement limit (mm)"),1.,500.,60.,key="c_limit")
    mat=Material(E*1e9,rho,fy*1e6)
    if "custom_nodes" not in st.session_state:
        st.session_state.custom_nodes,st.session_state.custom_members=triangle_tables()
        st.session_state.custom_rev=0
    a,b=st.columns([3,1])
    preset=a.selectbox(tr("建模範本","Starting template"),["Triangle",*kinds,"Empty"],format_func=lambda x:tr("三角形", "Triangle") if x=="Triangle" else tr("空白","Empty") if x=="Empty" else x,key="c_preset")
    if b.button(tr("載入範本","Load template"),key="c_load"):
        if preset=="Triangle": nt,mt=triangle_tables()
        elif preset=="Empty":
            nt,mt=triangle_tables(); nt=nt.iloc[:0]; mt=mt.iloc[:0]
        else: nt,mt=to_tables(bridge(preset,30,5,6,mat,Section.tube(250,12),100))
        st.session_state.custom_nodes,st.session_state.custom_members=nt,mt
        st.session_state.custom_rev+=1
    rev=st.session_state.custom_rev
    st.subheader(tr("1. 節點、支承與載重","1. Nodes, supports and loads"))
    st.caption(tr("x 向右、y 向上；Fy 輸入負值代表向下載重。fix x / fix y 勾選表示該方向位移固定。範本橋梁為 30 m × 5 m、6 節間。","Positive x right and y up; negative Fy acts downward. Check a restraint to fix displacement in that direction. Bridge templates use 30 m × 5 m and 6 panels."))
    cc=st.column_config
    ns=st.data_editor(st.session_state.custom_nodes,hide_index=True,num_rows="dynamic",width="stretch",key=f"c_nodes_{rev}",column_config={
        "id":cc.NumberColumn(tr("節點 ID","Node ID"),min_value=1,step=1,format="%d",required=True),
        "x_m":cc.NumberColumn("x (m)",default=0.),"y_m":cc.NumberColumn("y (m)",default=0.),
        "fix_x":cc.CheckboxColumn(tr("固定 x","Fix x"),default=False),"fix_y":cc.CheckboxColumn(tr("固定 y","Fix y"),default=False),
        "fx_kN":cc.NumberColumn("Fx (kN)",default=0.),"fy_kN":cc.NumberColumn("Fy (kN)",default=0.)})
    st.subheader(tr("2. 桿件連接","2. Member connectivity"))
    ms=st.data_editor(st.session_state.custom_members,hide_index=True,num_rows="dynamic",width="stretch",key=f"c_members_{rev}",column_config={
        "i":cc.NumberColumn(tr("起點 ID","Start ID"),min_value=1,step=1,format="%d",required=True),
        "j":cc.NumberColumn(tr("終點 ID","End ID"),min_value=1,step=1,format="%d",required=True)})
    st.session_state.custom_snapshot_nodes=ns.copy()
    st.session_state.custom_snapshot_members=ms.copy()
    # Save only when explicitly requested, without rebasing the editor's delta.
    da,db,dc=st.columns(3)
    da.download_button(tr("下載節點 CSV","Download nodes CSV"),ns.to_csv(index=False),"custom_nodes.csv",key="c_dn")
    db.download_button(tr("下載桿件 CSV","Download members CSV"),ms.to_csv(index=False),"custom_members.csv",key="c_dm")
    if dc.button(tr("保存目前模型","Keep current model"),key="c_save"):
        st.session_state.custom_nodes=ns.copy(); st.session_state.custom_members=ms.copy()
        st.session_state.custom_rev+=1
        st.rerun()
    st.caption(tr("編輯會在本次連線內保留，亦可按保存按鈕。載入範本會替換模型。","Edits persist across pages in this session. You can also keep the current model explicitly. Loading a template replaces it."))
    st.subheader(tr("3. 分析結果","3. Analysis results"))
    model=None
    try:
        model,ids=build_custom(ns,ms,mat,Section.tube(D,t))
        r=solve(model,sw,sf,bf,displacement_limit_mm=limit)
        show(model,r,ids)
    except (ValueError,TypeError,np.linalg.LinAlgError) as err:
        messages={"Complete every cell":"請填完每個欄位","Duplicate node ID":"節點 ID 重複","Duplicate node coordinates":"節點座標重複","Member references an unknown node ID":"桿件引用不存在的節點 ID","Isolated node":"有未連接桿件的節點","Invalid supports":"未設定有效支承","Invalid member":"桿件起訖點相同","Duplicate member":"有重複桿件","Unstable or ill-conditioned structure":"結構不穩定或數值條件不良；請檢查支承與三角化","Require 0 < 2t < D":"管厚須小於外徑的一半"}
        st.warning(tr("尚無法分析：","Cannot analyze yet: ")+(messages.get(str(err),str(err)) if zh else str(err)))
        if model is not None:
            fig=go.Figure()
            for i,j in model.members:
                fig.add_trace(go.Scatter(x=model.nodes[[i,j],0],y=model.nodes[[i,j],1],mode="lines",line=dict(color="#94a3b8",width=3),showlegend=False))
            fig.add_trace(go.Scatter(x=model.nodes[:,0],y=model.nodes[:,1],mode="markers+text",text=list(map(str,ids)),textposition="top center",showlegend=False))
            fig.update_yaxes(scaleanchor="x",scaleratio=1,title="y (m)")
            fig.update_xaxes(title="x (m)")
            plot_chart(fig,width="stretch")
    st.caption(tr("限 100 節點、400 桿件。所有桿件共用圓管斷面；不支援剛接、梁彎曲、拖曳繪圖或自訂拓樸最佳化。","Up to 100 nodes and 400 members. All members share a tube section; rigid joints, beam bending, drag-to-draw and custom topology optimization are not supported."))
elif page=="moving":
    st.header(tr("移動集中載重與軸力包絡","Moving point load and force envelope"))
    st.caption(tr("模擬單一垂直載重從左端移至右端，逐點靜態求解（非動力分析）；節點間載重線性分配。","Move one vertical point load from left to right, solving each position statically (not dynamic analysis); loads between nodes are linearly distributed."))
    L,mat,P,_,udl,sw,sf,bf,limit=setting(moving=True)
    a,b,c=st.columns(3)
    d,e,f=st.columns(3)
    kind=a.selectbox(tr("橋型","Type"),kinds,key="m_kind")
    H=b.number_input(tr("橋高 (m)","Height (m)"),1.,15.,5.,key="m_H")
    n=c.selectbox(tr("節間","Panels"),[4,6,8,10,12],index=1,key="m_n")
    D=d.number_input(tr("外徑 (mm)","Diameter (mm)"),50.,600.,250.,key="m_D")
    t=e.number_input(tr("管厚 (mm)","Wall (mm)"),2.,30.,12.,key="m_t")
    steps=f.selectbox(tr("掃描點數","Sample count"),[21,51,101],index=1,key="m_steps")
    sig=(kind,L,H,n,mat,D,t,P,udl,sw,sf,bf,limit,steps)
    if st.button(tr("執行移動載重分析","Run moving-load analysis"),key="m_run"):
        try:
            with st.spinner(tr("正在掃描載重位置…","Scanning load positions…")):
                st.session_state.m_result=moving_load(kind,L,H,n,mat,Section.tube(D,t),P,udl_kN_m=udl,self_weight=sw,stress_fs=sf,buckling_fs=bf,displacement_limit_mm=limit,steps=steps)
                st.session_state.m_signature=sig
        except (ValueError,np.linalg.LinAlgError) as err:
            st.session_state.m_signature=None
            st.error(str(err))
    if st.session_state.get("m_signature")==sig:
        df,env,critical=st.session_state.m_result
        p,model,r=critical
        a,b,c=st.columns(3)
        a.metric(tr("最大垂直位移","Peak vertical displacement"),f"{df.max_displacement_mm.max():.3f} mm")
        b.metric(tr("臨界載重位置","Critical load position"),f"{p*L:.3f} m")
        c.metric(tr("所有掃描點符合限制","All sampled positions feasible"),tr("是","Yes") if df.feasible.all() else tr("否","No"))
        st.caption(tr("另外包含各下弦節點，臨界位置以最大垂直位移判定。","All bottom nodes are additionally sampled; critical position is defined by peak vertical displacement."))
        labels={"position_m":tr("載重位置 (m)","Load position (m)"),"max_displacement_mm":tr("最大垂直位移 (mm)","Max vertical displacement (mm)")}
        fig=px.line(df,x="position_m",y="max_displacement_mm",labels=labels,markers=True)
        fig.add_hline(y=limit,line_dash="dash",line_color="#ef4444")
        plot_chart(fig,width="stretch")
        st.subheader(tr("限制使用率隨位置變化","Constraint utilization vs position"))
        fig=go.Figure()
        for k,name in [("stress_util",tr("應力","Stress")),("buckling_util",tr("挫屈","Buckling")),("displacement_util",tr("位移","Displacement"))]:
            fig.add_scatter(x=df.position_m,y=df[k],name=name,mode="lines")
        fig.add_hline(y=1,line_dash="dash",line_color="#ef4444")
        fig.update_layout(xaxis_title=labels["position_m"],yaxis_title=tr("使用率","Utilization"))
        plot_chart(fig,width="stretch")
        st.subheader(tr("各桿件軸力包絡","Member force envelope"))
        fig=go.Figure()
        fig.add_bar(x=env.member,y=env.min_force_kN,name=tr("最小軸力","Minimum force"),marker_color="#dc2626")
        fig.add_bar(x=env.member,y=env.max_force_kN,name=tr("最大軸力","Maximum force"),marker_color="#2563eb")
        fig.update_layout(barmode="group",xaxis_title=tr("桿件編號","Member ID"),yaxis_title=tr("軸力 (kN)","Axial force (kN)"))
        plot_chart(fig,width="stretch")
        st.dataframe(display_table(env).round(3),hide_index=True,width="stretch")
        a,b=st.columns(2)
        a.download_button(tr("下載載重掃描 CSV","Download load sweep CSV"),df.to_csv(index=False),"moving_load.csv",key="m_dl")
        b.download_button(tr("下載軸力包絡 CSV","Download force envelope CSV"),env.to_csv(index=False),"force_envelope.csv",key="m_env")
        if checkbox(tr("查看最大位移位置的結構","Inspect structure at peak displacement"),key="m_inspect"):
            show(model,r)
    else:
        st.caption(tr("設定改變後須重新執行分析。","Run analysis after settings change."))
else:
    st.header(tr("分析方法與驗證","Method and validation"))
    st.markdown(tr("直接勁度法：每個節點有兩個平移自由度。將桿件勁度組裝後施加零支承位移，先求未知位移，再反算反力、軸力。","Direct stiffness method: each node has two translational DOFs. Assemble member stiffness, apply zero support displacement, solve for unknown displacements, then recover reactions and axial forces."))
    st.latex(r"\mathbf K_{ff}\mathbf u_f=\mathbf F_f")
    st.latex(r"N=\frac{EA}{L}[-c,-s,c,s]\mathbf u_e")
    st.latex(r"P_{cr}=\frac{\pi^2EI}{(KL)^2}")
    st.markdown(tr("最佳化：固定跨度、材料與外載重，枚舉橋型、橋高、節間及圓管尺寸，先篩選應力、位移及理想 Euler 挫屈限制，再建立質量與位移的 Pareto 非支配解。自重等分至兩端節點。Euler 檢核假設理想鉸接 K=1，不考慮局部挫屈、殘留應力、接頭、平面外穩定或完整設計規範。","Optimization: hold span, material and external loads fixed, enumerate geometry and tubes, filter stress, deflection and ideal Euler limits, then identify mass–displacement Pareto designs. Self-weight is lumped at member ends. Ideal pinned K=1 Euler check excludes local buckling, residual stresses, connections, out-of-plane stability and full design codes."))
    m=Model(np.array([[0.,0.],[6.,0.],[3.,4.]]),[(0,1),(0,2),(1,2)],[0,1,3],np.array([[0.,0.],[0.,0.],[0.,-100000.]]),Material(),Section(.005,1e-5))
    r=solve(m); st.subheader(tr("三角形手算驗證","Triangle benchmark"))
    actual=np.r_[r['R'][[0,1,3]]/1000,r['members'].force_kN,r['u'][[2,4,5]]*1000]
    expected=np.array([0,50,50,37.5,-62.5,-62.5,.225,.1125,-.475])
    st.dataframe(pd.DataFrame({"Quantity":["RAx kN","RAy kN","RBy kN","NAB kN","NAC kN","NBC kN","uBx mm","uCx mm","uCy mm"],tr("手算","Analytical"):expected,tr("程式","Computed"):actual,tr("絕對誤差","Absolute difference"):abs(actual-expected)}),hide_index=True)
