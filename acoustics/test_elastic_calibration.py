import unittest
from copy import deepcopy
import numpy as np
from elastic_calibration import build_gain_law, apply_gain_law


class ElasticCalibration(unittest.TestCase):
    def setUp(self):
        self.context = dict(probe='MWB45', materials={'steel': [7850,5920,3240]},
                            spectrum=[3e6,5e6], source_normalization='1 N',path_family='TT_DIRECT')
        self.refs = [dict(response_kind='ELASTIC_CALIBRATION_REFERENCE',context=deepcopy(self.context),
                         reference_id=str(path),solver_revision='TEST_ANALYTIC_FIXTURE',
                         path_mm=path,peak_displacement_m=peak)
                     for path,peak in [(25,1e-12),(50,.5e-12),(75,.25e-12)]]
        self.record = dict(model='FINITE_3D_CRACK_WEDGE_SINGLE_TRANSMISSION_RADIATIVE_PORT_V1',
                           elastic_calibration_context=deepcopy(self.context),
                           time_us=[1,2,3,4,5],rf_displacement_m=[-1e-12]*5,
                           envelope_displacement_m=[1e-12]*5,calibration_applied=False)

    def test_reference_peaks_reach_target_and_raw_is_immutable(self):
        law=build_gain_law(self.refs,self.context,2e-12)
        for ref in self.refs:
            record=deepcopy(self.record)
            record['rf_displacement_m']=[-ref['peak_displacement_m']]*5
            record['envelope_displacement_m']=[ref['peak_displacement_m']]*5
            original=deepcopy(record)
            out=apply_gain_law(record,[ref['path_mm']]*5,law,self.context)
            np.testing.assert_allclose(out['elastic_correction']['envelope_displacement_m'],2e-12,rtol=1e-14)
            self.assertEqual(record,original)
            self.assertEqual(out['rf_displacement_m'],record['rf_displacement_m'])

    def test_interpolation_transfer_and_no_extrapolation(self):
        law=build_gain_law(self.refs,self.context,1e-12)
        out=apply_gain_law(self.record,[24,25,37.5,75,76],law,self.context,6.020599913279624)
        correction=out['elastic_correction']
        self.assertEqual(correction['supported'],[False,True,True,True,False])
        self.assertIsNone(correction['rf_displacement_m'][0])
        self.assertIsNone(correction['rf_displacement_m'][-1])
        self.assertAlmostEqual(correction['gain_db'][2],9.030899869919436)
        self.assertLess(correction['rf_displacement_m'][2],0)
        with self.assertRaises(ValueError):
            apply_gain_law(out,[25]*5,law,self.context)

    def test_refuse_scalar_mismatched_and_untraceable_references(self):
        for field,value in [('response_kind','DIRECT_SCALAR_KIRCHHOFF_BROADBAND'),
                            ('solver_revision',''),('path_mm',25),('peak_displacement_m',0)]:
            refs=deepcopy(self.refs);refs[1][field]=value
            with self.assertRaises(ValueError):build_gain_law(refs,self.context,1e-12)
        context=deepcopy(self.context);context['path_family']='PT'
        with self.assertRaises(ValueError):build_gain_law(self.refs,context,1e-12)
        law=build_gain_law(self.refs,self.context,1e-12)
        with self.assertRaises(ValueError):apply_gain_law(self.record,[25]*5,law,context)
        scalar=deepcopy(self.record);scalar['model']='DIRECT_SCALAR_KIRCHHOFF_BROADBAND'
        with self.assertRaises(ValueError):apply_gain_law(scalar,[25]*5,law,self.context)

    def test_paths_must_be_explicit_and_finite(self):
        law=build_gain_law(self.refs,self.context,1e-12)
        for paths in ([25], [25,25,float('nan'),25,25]):
            with self.assertRaises(ValueError):apply_gain_law(self.record,paths,law,self.context)


if __name__=='__main__':unittest.main()
