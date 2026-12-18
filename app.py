"""Streamlit 教育性結構分析平台。"""
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import numpy as np
import pandas as pd
from functools import partial
from structural import Material,Section,bridge,solve
from study import scan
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
lang=st.sidebar.radio("語言 / Language",["繁體中文","English"],key="lang")
zh=lang=="繁體中文"
def tr(a,b): return a if zh else b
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
    "displacement_util":"位移使用率"
}
def display_table(df):
    out=df.copy()
    if zh:
        if "group" in out:
            out["group"]=out["group"].replace({"top":"上弦","bottom":"下弦","vertical":"豎桿","diagonal":"斜桿"})
        if "status" in out:
            out["status"]=out["status"].replace({"ok":"成功"})
        out=out.rename(columns=column_zh)
    return out
pages={"home":("首頁","Home"),"analysis":("結構分析","Analysis"),"study":("參數研究","Parametric study"),"opt":("設計最佳化","Optimization"),"theory":("理論與驗證","Theory & validation")}
page=st.sidebar.radio(tr("功能","Navigation"),list(pages),format_func=lambda x:tr(*pages[x]),key="page")
st.title("StructLab")
st.caption(tr("二維桁架分析與設計最佳化","2D truss analysis and design optimization"))
st.info(tr("教育及概念設計用途。本工具為理想化線彈性模型，非工程規範檢核，不可用於實際結構安全認證。","Educational and conceptual design only. Idealized linear elastic model, not a code compliance or structural safety certification tool."))
kinds=["Pratt","Howe","Warren","Warren+"]
def setting():
    with st.sidebar:
        st.subheader(tr("共同設定","Shared settings"))
        L=number_input(tr("跨度 (m)","Span (m)"),10.,60.,30.,key="span")
        E=number_input(tr("彈性模數 (GPa)","Young's modulus (GPa)"),10.,300.,200.,key="E")
        rho=number_input(tr("密度 (kg/m³)","Density (kg/m³)"),500.,15000.,7850.,key="rho")
        fy=number_input(tr("降伏強度 (MPa)","Yield strength (MPa)"),10.,1000.,250.,key="fy")
        P=number_input(tr("集中載重 (kN)","Point load (kN)"),0.,1000.,100.,key="P")
        pos=slider(tr("載重位置 (% 跨度)","Load position (% span)"),0,100,50,key="position")/100
        udl=number_input(tr("等效均布載重 (kN/m)","Equivalent UDL (kN/m)"),0.,100.,0.,key="udl")
        sw=checkbox(tr("納入桿件自重","Include member self-weight"),True,key="sw")
        sf=number_input(tr("應力安全係數","Stress safety factor"),1.,5.,1.5,key="sf")
        bf=number_input(tr("Euler 挫屈安全係數","Euler buckling safety factor"),1.,5.,2.,key="bf")
        ratio=selectbox(tr("容許垂直位移 L/n","Vertical deflection limit L/n"),[200,360,500,800],index=2,key="ratio")
    return L,Material(E*1e9,rho,fy*1e6),P,pos,udl,sw,sf,bf,L*1000/ratio

def draw(model,r,mode,scale,labels=False):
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
                               font=dict(size=9,color="#475569"),bgcolor="rgba(255,255,255,0.75)")
        if mode=='def':
            d=xy+scale*u
            fig.add_trace(go.Scatter(x=d[[i,j],0],y=d[[i,j],1],mode="lines",line=dict(color="#2563eb",width=3),name=tr("放大變形","Scaled deformation"),showlegend=i==model.members[0][0] and j==model.members[0][1],hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=xy[:,0],y=xy[:,1],mode="markers+text",text=[str(i+1) for i in range(len(xy))],textposition="top center",marker=dict(color="#475569",size=6),showlegend=False,hoverinfo="text"))
    for idx in sorted(set(d//2 for d in model.fixed)):
        fig.add_annotation(x=xy[idx,0],y=xy[idx,1],text="▲" if 2*idx in model.fixed else "△",showarrow=False,yshift=-12,font=dict(size=19,color="#64748b"))
    for idx,(fx,fy) in enumerate(model.forces.reshape(-1,2)):
        if abs(fy)>1e-6:
            fig.add_annotation(x=xy[idx,0],y=xy[idx,1],ax=0,ay=-30 if fy<0 else 30,showarrow=True,arrowhead=2,arrowcolor="#ea580c",text=f"{fy/1000:.1f} kN",font=dict(size=10,color="#ea580c"))
    for idx in sorted(set(d//2 for d in model.fixed)):
        for axis,force in enumerate(r['R'].reshape(-1,2)[idx]):
            if abs(force)>1e-5:
                fig.add_annotation(x=xy[idx,0],y=xy[idx,1],ax=-45*np.sign(force) if axis==0 else 0,ay=45*np.sign(force) if axis==1 else 0,showarrow=True,arrowhead=2,arrowcolor="#059669",text=f"R{'x' if axis==0 else 'y'}={force/1000:.1f} kN",font=dict(size=10,color="#059669"))
    span=float(np.ptp(xy[:,0])); height=float(np.ptp(xy[:,1]))
    fig.add_annotation(x=span/2,y=-height*.42,text=f"L = {span:g} m",showarrow=False)
    fig.add_annotation(x=span*1.02,y=height/2,text=f"H = {height:g} m",showarrow=False)
    fig.update_yaxes(scaleanchor="x",scaleratio=1,title="y (m)")
    fig.update_xaxes(title="x (m)")
    fig.update_layout(height=470,margin=dict(l=15,r=15,t=20,b=15),legend=dict(orientation="h"))
    return fig

def show(model,result):
    m=result['metrics']; cols=st.columns(4)
    for c,label,v in zip(cols,[tr("桿件質量","Member mass"),tr("最大垂直位移","Max vertical displacement"),tr("最大絕對應力","Max absolute stress"),tr("最大挫屈使用率","Max Euler utilization")],[f"{m['mass_kg']/1000:.2f} t",f"{m['max_displacement_mm']:.2f} mm",f"{m['max_stress_MPa']:.2f} MPa",f"{m['buckling_util']:.2f}"]): c.metric(label,v)
    (st.success if m['feasible'] else st.warning)(tr("符合所設定的簡化限制","Meets selected simplified limits") if m['feasible'] else tr("超過至少一項所設定的限制","Exceeds at least one selected limit"))
    mode=st.radio(tr("結構圖","View"),["force","def","util"],format_func=lambda m:{"force":tr("軸力","Axial force"),"def":tr("變形","Deformation"),"util":tr("使用率","Utilization")}[m],horizontal=True,key="mode")
    scale=slider(tr("變形放大倍率","Deformation scale"),1,200,50,key="scale") if mode=='def' else 1
    labels=checkbox(tr("顯示桿件編號","Show member IDs"),value=True,key="member_labels")
    st.plotly_chart(draw(model,result,mode,scale,labels),width='stretch')
    for title,key in [(tr("桿件結果","Member results"),"members"),(tr("節點與反力","Nodes and reactions"),"nodes")]:
        st.subheader(title); st.dataframe(display_table(result[key]).round(4),hide_index=True,width='stretch')
        st.download_button(tr("下載 CSV","Download CSV"),result[key].to_csv(index=False).encode('utf-8-sig'),file_name=f"{key}.csv",key=f"download_{key}")

if page=="home":
    st.header(tr("從單一結構到大量設計比較","From one structure to many designs"))
    st.markdown(tr("StructLab 使用直接勁度法求解二維桁架，透過參數枚舉產生模擬資料，分析材料用量、應力及變形的關係。請從左側選擇功能。","StructLab solves planar trusses using the direct stiffness method and generates numerical datasets to compare material use, stress and displacement. Choose a module in the sidebar."))
    m=bridge("Pratt",30,5,6,Material(),Section.tube(250,12),100)
    st.plotly_chart(draw(m,solve(m,True),"force",1),width='stretch')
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
            df=st.session_state.results; valid=df[df.status=='ok']; feasible=valid[valid.feasible]; front=valid[valid.pareto].sort_values('mass_kg')
            a,b,c=st.columns(3); a.metric(tr("已求解","Solved"),len(valid)); b.metric(tr("可行方案","Feasible"),len(feasible)); c.metric("Pareto",len(front))
            if not valid.empty:
                labels={"mass_kg":tr("桿件質量 (kg)","Member mass (kg)"),"max_displacement_mm":tr("最大垂直位移 (mm)","Max vertical displacement (mm)"),"height_m":tr("橋高 (m)","Height (m)"),"kind":tr("橋型","Type"),"max_stress_MPa":tr("最大應力 (MPa)","Max stress (MPa)"),"feasible":tr("符合限制","Feasible")}
                if page=="study":
                    st.plotly_chart(px.box(valid,x="kind",y="max_displacement_mm",color="kind",labels=labels),width='stretch')
                    st.plotly_chart(px.scatter(valid,x="height_m",y="max_displacement_mm",color="kind",hover_data=["panels","diameter_mm","thickness_mm"],labels=labels),width='stretch')
                    corr=valid[["height_m","panels","diameter_mm","thickness_mm","mass_kg","max_displacement_mm","max_stress_MPa","buckling_util"]].corr(method="spearman")
                    st.subheader(tr("Spearman 等級相關係數（模擬資料）","Spearman rank correlation (simulation data)"))
                    st.plotly_chart(px.imshow(corr, zmin=-1,zmax=1,color_continuous_scale="RdBu_r",aspect="auto"),width='stretch')
                    st.dataframe(corr.style.format("{:.3f}"),width='stretch')
                    sensitivity=corr["max_displacement_mm"].loc[["height_m","panels","diameter_mm","thickness_mm"]].dropna().sort_values()
                    st.subheader(tr("位移敏感度","Displacement sensitivity"))
                    st.plotly_chart(px.bar(x=sensitivity.values,y=sensitivity.index,orientation="h",labels={"x":"Spearman ρ","y":tr("參數","Parameter")}),width='stretch')
                    st.caption(tr("相關係數不是因果關係；不同橋型及其他變數可能影響結果。","Correlation is not causation; other variables and truss types may confound results."))
                else:
                    fig=px.scatter(valid,x="mass_kg",y="max_displacement_mm",color="feasible",color_discrete_map={True:"#2563eb",False:"#94a3b8"},hover_data=["kind","height_m","panels","diameter_mm","thickness_mm"],labels=labels)
                    fig.add_hline(y=limit,line_dash="dash",line_color="#ef4444")
                    if len(front): fig.add_trace(go.Scatter(x=front.mass_kg,y=front.max_displacement_mm,mode="lines+markers",name="Pareto",line=dict(color="#0d9488",width=3)))
                    st.plotly_chart(fig,width='stretch')
                    if len(feasible):
                        best=feasible.sort_values(["mass_kg","max_displacement_mm"]).iloc[0]
                        st.success(tr("最輕可行方案","Lightest feasible design")+f": {best.kind}, H={best.height_m} m, n={best.panels}, D={best.diameter_mm} mm, t={best.thickness_mm} mm, {best.mass_kg/1000:.3f} t")
                        baseline=bridge(st.session_state.get("kind","Pratt"),L,st.session_state.get("height",5.),st.session_state.get("panels",6),mat,Section.tube(st.session_state.get("D",250.),st.session_state.get("t",12.)),P,pos,udl)
                        base=solve(baseline,sw,sf,bf,displacement_limit_mm=limit)['metrics']
                        st.subheader(tr("與原始分析設計比較","Comparison with analysis design"))
                        st.dataframe(pd.DataFrame({tr("指標","Metric"):[tr("質量 (kg)","Mass (kg)"),tr("最大垂直位移 (mm)","Max vertical displacement (mm)")],tr("原始設計","Original"):[base['mass_kg'],base['max_displacement_mm']],tr("最輕可行方案","Lightest feasible"):[best.mass_kg,best.max_displacement_mm]}),hide_index=True)
                        if checkbox(tr("查看最佳方案完整分析","Inspect best design"),key="inspect"):
                            model=bridge(best.kind,L,best.height_m,int(best.panels),mat,Section.tube(best.diameter_mm,best.thickness_mm),P,pos,udl)
                            show(model,solve(model,sw,sf,bf,displacement_limit_mm=limit))
                    else: st.warning(tr("沒有可行方案，請擴大搜尋範圍。","No feasible design; expand the search range."))
            st.dataframe(display_table(df).round(4),hide_index=True,width='stretch')
            st.download_button(tr("下載完整模擬資料","Download simulations"),df.to_csv(index=False).encode("utf-8-sig"),"structlab_simulations.csv",key="download_study")
else:
    st.header(tr("分析方法與驗證","Method and validation"))
    st.markdown(tr("直接勁度法：每個節點有兩個平移自由度。將桿件勁度組裝後施加零支承位移，先求未知位移，再反算反力、軸力。","Direct stiffness method: each node has two translational DOFs. Assemble member stiffness, apply zero support displacement, solve for unknown displacements, then recover reactions and axial forces."))
    st.latex(r"\mathbf K_{ff}\mathbf u_f=\mathbf F_f")
    st.latex(r"N=\frac{EA}{L}[-c,-s,c,s]\mathbf u_e")
    st.latex(r"P_{cr}=\frac{\pi^2EI}{(KL)^2}")
    st.markdown(tr("最佳化：固定跨度、材料與外載重，枚舉橋型、橋高、節間及圓管尺寸，先篩選應力、位移及理想 Euler 挫屈限制，再建立質量與位移的 Pareto 非支配解。自重等分至兩端節點。Euler 檢核假設理想鉸接 K=1，不考慮局部挫屈、殘留應力、接頭、平面外穩定或完整設計規範。","Optimization: hold span, material and external loads fixed, enumerate geometry and tubes, filter stress, deflection and ideal Euler limits, then identify mass–displacement Pareto designs. Self-weight is lumped at member ends. Ideal pinned K=1 Euler check excludes local buckling, residual stresses, connections, out-of-plane stability and full design codes."))
    from structural import Model
    m=Model(np.array([[0.,0.],[6.,0.],[3.,4.]]),[(0,1),(0,2),(1,2)],[0,1,3],np.array([[0.,0.],[0.,0.],[0.,-100000.]]),Material(),Section(.005,1e-5))
    r=solve(m); st.subheader(tr("三角形手算驗證","Triangle benchmark"))
    actual=np.r_[r['R'][[0,1,3]]/1000,r['members'].force_kN,r['u'][[2,4,5]]*1000]
    expected=np.array([0,50,50,37.5,-62.5,-62.5,.225,.1125,-.475])
    st.dataframe(pd.DataFrame({"Quantity":["RAx kN","RAy kN","RBy kN","NAB kN","NAC kN","NBC kN","uBx mm","uCx mm","uCy mm"],tr("手算","Analytical"):expected,tr("程式","Computed"):actual,tr("絕對誤差","Absolute difference"):abs(actual-expected)}),hide_index=True)
