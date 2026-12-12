"""Dossier bridge invariants: immutable capture data and geometric covariance."""
import copy
import json
from pathlib import Path
import unittest
import numpy as np
from elastic_workbench import configuration
from acoustics.dossier_crack import calculate, frame

ROOT=Path(__file__).parent

class ElasticDossier(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=configuration((ROOT/'assets/OUVRIR_TWIN_MANUEL_FR.html').read_text())
        cls.data['indications']=cls.data['indications'][:1]
        # Shorter crack retains meaningful oscillatory finite-surface integration.
        cls.data['indications'][0]['length_mm']=2.
        cls.data['indications'][0]['width_mm']=1.
        cls.pose=dict(azimuth_deg=-50.,z_mm=-100.,heading_deg=0.)

    def test_comparison_does_not_mutate_dossier_or_normalize_curves(self):
        data=copy.deepcopy(self.data);data['private_record_marker']={'rf':[1.,-2.,3.]}
        before=copy.deepcopy(data)
        result=calculate(data,'MF1',self.pose,density=7850,longitudinal_speed=5920,variant=('length_mm',3.))
        self.assertEqual(data,before)
        self.assertFalse(result['operator_connected'])
        a,b=result['results']['reference'],result['results']['variant']
        self.assertEqual(a['time_us'],b['time_us'])
        self.assertEqual(a['surface_quadrature'],b['surface_quadrature'])
        self.assertNotEqual(a['peak_displacement_m'],b['peak_displacement_m'])
        self.assertAlmostEqual(result['peak_change_db'],20*np.log10(b['peak_displacement_m']/a['peak_displacement_m']))
        json.dumps(result,allow_nan=False)

    def test_cylindrical_rotation_covariance(self):
        first=calculate(self.data,'MF1',self.pose,density=7850,longitudinal_speed=5920)
        data=copy.deepcopy(self.data);data['indications'][0]['azimuth_deg']+=10
        pose=dict(self.pose,azimuth_deg=self.pose['azimuth_deg']+10)
        second=calculate(data,'MF1',pose,density=7850,longitudinal_speed=5920)
        np.testing.assert_allclose(first['results']['reference']['rf_displacement_m'],second['results']['reference']['rf_displacement_m'],rtol=1e-8,atol=1e-21)

    def test_invalid_material_and_variant_and_scan_bounds(self):
        for extra in [dict(density=-1,longitudinal_speed=5920),dict(density=7850,longitudinal_speed=1000),dict(density=7850,longitudinal_speed=5920,variant=('depth_mm',11))]:
            with self.assertRaises(ValueError):calculate(self.data,'MF1',self.pose,**extra)
        with self.assertRaises(ValueError):calculate(self.data,'MF1',dict(self.pose,azimuth_deg=20),density=7850,longitudinal_speed=5920)

    def test_frame_matches_operator_convention(self):
        n,u=frame(-50,0,45,0)
        a=np.radians(-50)
        np.testing.assert_allclose(n,[np.cos(a)/np.sqrt(2),np.sin(a)/np.sqrt(2),-1/np.sqrt(2)],atol=1e-15)
        np.testing.assert_allclose(u,[np.sin(a),-np.cos(a),0],atol=1e-15)
        for roll in [0,15,90]:
            n,u=frame(-50,5,50,roll)
            self.assertAlmostEqual(np.linalg.norm(n),1)
            self.assertAlmostEqual(np.linalg.norm(u),1)
            self.assertAlmostEqual(float(np.dot(n,u)),0)

if __name__=='__main__':unittest.main()
