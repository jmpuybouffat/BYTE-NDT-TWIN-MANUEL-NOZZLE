import unittest
import json
from acoustics.operator_calibration import build

class OperatorCalibration(unittest.TestCase):
    def test_computed_references_and_clock_fit(self):
        config=dict(steel_density=7850,steel_longitudinal=5920,wedge_density=1050,wedge_longitudinal=2362.2,wedge_shear=1100,wedge_source_height=8,engine_revision='TEST')
        data=dict(mwb=dict(frequency_MHz=4,refracted_angle_deg=45,probe_id='MWB'),material=dict(VT_m_s=3240),
                  block=dict(length_mm=120,width_mm=40,thickness_mm=25,reflections_before_target=0,holes=[dict(id='H'+str(i),x_mm=30*i,depth_mm=5*i,diameter_mm=3,length_mm=10) for i in [1,2,3]]))
        profile=build(data,config,'TEST')
        self.assertFalse(profile['active']);self.assertFalse(profile['instrument_qualification'])
        self.assertEqual(len(profile['references']),3)
        self.assertLess(profile['time_readout']['max_reference_residual_mm'],.1)
        for ref in profile['references']:
            self.assertGreater(ref['peak_displacement_m'],0)
            self.assertLess(ref['relative_spectrum_refinement'],1e-5)
            self.assertEqual(ref['rf']['configuration'],config)
            self.assertEqual(ref['rf']['probe'],data['mwb'])
        json.dumps(profile,allow_nan=False)
        with self.assertRaises(ValueError):
            build({**data,'block':{**data['block'],'reflections_before_target':1}},config,'TEST')

if __name__=='__main__':unittest.main()
