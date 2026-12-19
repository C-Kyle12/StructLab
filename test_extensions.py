import unittest
import numpy as np
from structural import Material,Section,bridge,solve
from custom import triangle_tables,build_custom,to_tables,editor_payload,editor_tables
from study import moving_load

class TestExtensions(unittest.TestCase):
    def setUp(self):
        self.mat=Material()
        self.sec=Section(.005,1e-5)

    def test_editor_roundtrip(self):
        n,m=triangle_tables()
        nn,mm=editor_tables(editor_payload(n,m))
        model,_=build_custom(nn,mm,self.mat,self.sec)
        np.testing.assert_allclose(solve(model)["members"].force_kN,[37.5,-62.5,-62.5],atol=1e-8)
        empty=editor_tables({"nodes":[],"members":[]})
        self.assertTrue(all(t.empty for t in empty))

    def test_editor_rejects_duplicate_edges_and_nodes(self):
        n,m=triangle_tables()
        payload=editor_payload(n,m)
        payload["members"].append(dict(payload["members"][0]))
        with self.assertRaises(ValueError): editor_tables(payload)
        payload=editor_payload(n,m)
        payload["nodes"][1]["x_m"]=0.
        with self.assertRaises(ValueError): editor_tables(payload)

    def test_custom_triangle_remapped_ids(self):
        n,m=triangle_tables()
        n["id"]=[10,30,21]
        m["i"]=[10,10,30]; m["j"]=[30,21,21]
        model,ids=build_custom(n,m,self.mat,self.sec)
        self.assertEqual(ids,[10,30,21])
        r=solve(model)
        np.testing.assert_allclose(r["members"].force_kN,[37.5,-62.5,-62.5],atol=1e-8)
        np.testing.assert_allclose(r["u"][[2,4,5]]*1000,[.225,.1125,-.475],atol=1e-8)

    def test_bad_inputs_and_unstable(self):
        n,m=triangle_tables()
        for col,val in [("id",2),("x_m",6.)]:
            bad=n.copy(); bad.loc[0,col]=val
            with self.assertRaises(ValueError): build_custom(bad,m,self.mat,self.sec)
        bad=m.copy(); bad.loc[0,"j"]=999
        with self.assertRaises(ValueError): build_custom(n,bad,self.mat,self.sec)
        bad=m.copy(); bad.loc[1]=bad.loc[0]
        with self.assertRaises(ValueError): solve(build_custom(n,bad,self.mat,self.sec)[0])
        n["fix_y"]=False
        with self.assertRaises(ValueError): solve(build_custom(n,m,self.mat,self.sec)[0])

    def test_preset_roundtrip(self):
        for kind in ("Pratt","Howe","Warren","Warren+"):
            source=bridge(kind,30,5,6,self.mat,self.sec,100,.37,3)
            n,m=to_tables(source)
            model,_=build_custom(n,m,self.mat,self.sec)
            a,b=solve(source,True),solve(model,True)
            np.testing.assert_allclose(a["u"],b["u"],atol=1e-12)
            np.testing.assert_allclose(a["R"],b["R"],atol=1e-7)

    def test_moving_envelopes_and_symmetry(self):
        for kind in ("Pratt","Howe","Warren","Warren+"):
            d,e,(p,model,r)=moving_load(kind,30,5,6,self.mat,self.sec,100,steps=21,self_weight=False)
            self.assertAlmostEqual(d.position_m.iloc[0],0)
            self.assertAlmostEqual(d.position_m.iloc[-1],30)
            self.assertAlmostEqual(d.loc[(d.position_m-p*30).abs().idxmin(),"max_displacement_mm"],d.max_displacement_mm.max())
            np.testing.assert_allclose(d.max_displacement_mm,d.max_displacement_mm[::-1],atol=1e-8)
            self.assertAlmostEqual(r["metrics"]["max_displacement_mm"],d.max_displacement_mm.max())
            for member in e.itertuples():
                for x,v in [(member.min_at_m,member.min_force_kN),(member.max_at_m,member.max_force_kN)]:
                    case=solve(bridge(kind,30,5,6,self.mat,self.sec,100,x/30))
                    self.assertAlmostEqual(case["members"].force_kN.iloc[member.member-1],v,places=7)

    def test_zero_load_and_end_reactions(self):
        d,e,_=moving_load("Warren",30,5,6,self.mat,self.sec,0,steps=21,self_weight=False)
        np.testing.assert_allclose(d.max_displacement_mm,0)
        np.testing.assert_allclose(e[["min_force_kN","max_force_kN"]],0)
        for p in [0.,.28,1.]:
            model=bridge("Warren",30,5,6,self.mat,self.sec,100,p)
            r=solve(model)
            n=model.nodes
            self.assertAlmostEqual(r["R"][1]/1000,100*(1-p),places=7)
            self.assertAlmostEqual(r["R"][2*6+1]/1000,100*p,places=7)

if __name__=="__main__": unittest.main()
