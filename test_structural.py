import unittest
import numpy as np
from structural import Material,Section,Model,solve,bridge
from study import scan
class TestStructural(unittest.TestCase):
    def test_triangle(self):
        f=np.array([[0.,0.],[0.,0.],[0.,-100000.]])
        m=Model(np.array([[0.,0.],[6.,0.],[3.,4.]]),[(0,1),(0,2),(1,2)],[0,1,3],f,Material(),Section(.005,1e-5))
        r=solve(m)
        np.testing.assert_allclose(r['u']*1000,[0,0,.225,0,.1125,-.475],atol=1e-9)
        np.testing.assert_allclose(r['R']/1000,[0,50,0,50,0,0],atol=1e-9)
        np.testing.assert_allclose(r['members'].force_kN,[37.5,-62.5,-62.5],atol=1e-9)
        np.testing.assert_allclose(r['members'].stress_MPa,[7.5,-12.5,-12.5],atol=1e-9)
        np.testing.assert_allclose(r['K'],r['K'].T,atol=1e-8)
    def test_bridges(self):
        for kind in ('Pratt','Howe','Warren','Warren+'):
            for n in (4,6,12):
                for sw in (False,True):
                    m=bridge(kind,30,5,n,Material(),Section.tube(220,10),100,.37,10)
                    r=solve(m,sw)
                    self.assertLess(r['metrics']['residual_N'],1e-5)
                    F=r['F'].reshape(-1,2); R=r['R'].reshape(-1,2)
                    np.testing.assert_allclose((F+R).sum(axis=0),[0,0],atol=1e-5)
                    total=F+R; moment=np.sum(m.nodes[:,0]*total[:,1]-m.nodes[:,1]*total[:,0])
                    self.assertAlmostEqual(moment,0,places=5)
                    if not sw:
                        np.testing.assert_allclose(R[:,1].sum(),400000,atol=1e-5)
    def test_unstable(self):
        m=Model(np.array([[0.,0.],[1.,0.]]),[(0,1)],[0,1],np.zeros((2,2)),Material(),Section(.01,.001))
        with self.assertRaises(ValueError): solve(m)
    def test_axial_bar_and_euler(self):
        section=Section.tube(200,10)
        m=Model(np.array([[0.,0.],[2.,0.]]),[(0,1)],[0,1,3],
                np.array([[0.,0.],[10000.,0.]]),Material(),section)
        r=solve(m)
        self.assertAlmostEqual(r['u'][2],10000*2/(Material().E*section.A))
        self.assertAlmostEqual(r['members'].force_kN.iloc[0],10)
        self.assertAlmostEqual(r['members'].euler_kN.iloc[0],np.pi**2*Material().E*section.I/4/1000)
        m.forces[1,0]=-10000
        r=solve(m)
        self.assertAlmostEqual(r['members'].buckling_util.iloc[0],10/(r['members'].euler_kN.iloc[0]/2))
    def test_distributed_load_resultant(self):
        m=bridge('Warren',30,5,6,Material(),Section.tube(220,10),100,.37,10)
        r=solve(m,False)
        f=r['F'].reshape(-1,2)
        self.assertAlmostEqual(f[:,1].sum(),-400000)
        self.assertAlmostEqual(np.dot(m.nodes[:,0],f[:,1]),-100000*11.1-300000*15)
        w=solve(m,True)
        self.assertAlmostEqual((w['F']-r['F']).sum(),-w['metrics']['mass_kg']*9.81,places=6)
    def test_scan(self):
        d=scan(['Pratt','Warren'],[4,5],[4,6],[220,300],[10],span=30,material=Material(),P_kN=100,displacement_limit_mm=100)
        self.assertEqual(len(d),16)
        self.assertTrue((d.status=='ok').all())
        self.assertTrue(d.feasible.any()); self.assertTrue(d.pareto.any())
        for _,a in d[d.pareto].iterrows():
            b=d[d.feasible]
            self.assertFalse(((b.mass_kg<=a.mass_kg)&(b.max_displacement_mm<=a.max_displacement_mm)&((b.mass_kg<a.mass_kg)|(b.max_displacement_mm<a.max_displacement_mm))).any())
if __name__=='__main__': unittest.main()
