import json
import unittest
from unittest.mock import patch
import numpy as np
from acoustics.crack_broadband_3d import PreparedBand,synthesize
from acoustics.finite_crack_3d import prepare
from acoustics.finite_crack_force_port import transfer_global
from acoustics.elastic_interface import Solid


class Broadband3DTests(unittest.TestCase):
    def test_exact_delay_phase_and_physical_amplitude(self):
        frequencies=np.linspace(.5e6,1.5e6,65);time=np.linspace(0,7,701)
        density=np.exp(-.5*((frequencies-1e6)/.2e6)**2)
        gain=(2+1j)*1e-12;delay=3e-6
        out=synthesize(frequencies,gain*np.exp(2j*np.pi*frequencies*delay),density,time,force_N=2)
        peak=np.argmax(out['envelope_displacement_m']);self.assertAlmostEqual(time[peak],3,places=10)
        self.assertAlmostEqual(out['rf_displacement_m'][peak]/1e-12,4,places=10)
        self.assertAlmostEqual(out['analytic_imag_displacement_m'][peak]/1e-12,2,places=10)
        self.assertAlmostEqual(out['envelope_displacement_m'][peak]/1e-12,2*np.sqrt(5),places=10)

    def test_actual_crack_band_movement_rotation_restore_and_json(self):
        solid=Solid(7850,5920,3240);frequencies=np.linspace(.5e6,1.5e6,33)
        band=PreparedBand(tuple(prepare(solid,1,.75,float(f),(4,4),tail=30,retain_matrix=False) for f in frequencies))
        time=np.linspace(0,7,701);density=np.exp(-.5*((frequencies-1e6)/.2e6)**2)
        arguments=dict(center_mm=[0,0,0],normal=[0,0,1],length_axis=[1,0,0],sources_mm=[[.3,.2,-8]],polarizations=[[0,0,1]],weights=[1],excitation_density=density,time_us=time)
        reference=band.evaluate(**arguments)
        coarse=PreparedBand(band.cracks[::2]).evaluate(**dict(arguments,excitation_density=density[::2]))
        self.assertLess(np.linalg.norm(np.array(reference['rf_displacement_m'])-coarse['rf_displacement_m'])/np.linalg.norm(reference['rf_displacement_m']),.002)
        moved=band.evaluate(**dict(arguments,sources_mm=[[1.3,.2,-8]]))
        a=.3
        rotated=band.evaluate(**dict(arguments,normal=[np.sin(a),0,np.cos(a)],length_axis=[np.cos(a),0,-np.sin(a)]))
        restored=band.evaluate(**arguments)
        x=np.array(reference['rf_displacement_m'])
        self.assertGreater(np.linalg.norm(x),0)
        self.assertGreater(np.linalg.norm(x-moved['rf_displacement_m'])/np.linalg.norm(x),.01)
        self.assertGreater(np.linalg.norm(x-rotated['rf_displacement_m'])/np.linalg.norm(x),.01)
        np.testing.assert_array_equal(x,restored['rf_displacement_m'])
        archive=json.loads(json.dumps(reference))
        np.testing.assert_array_equal(x,archive['rf_displacement_m'])
        self.assertFalse(archive['operator_connected']);self.assertFalse(archive['calibration_applied'])
        self.assertGreater(band.factor_storage_bytes,0)

    def test_pose_snapshot_survives_concurrent_caller_mutation(self):
        solid=Solid(7850,5920,3240);f=np.linspace(.8e6,1.2e6,3)
        band=PreparedBand(tuple(prepare(solid,1,.75,float(v),(2,2),tail=20,retain_matrix=False) for v in f))
        sources=np.array([[.3,.2,-8.]])
        args=dict(center_mm=[0,0,0],normal=[0,0,1],length_axis=[1,0,0],sources_mm=sources,
                  polarizations=[[0,0,1]],weights=[1],excitation_density=[1,1,1],time_us=np.linspace(0,1,101))
        baseline=band.evaluate(**args)
        calls=[]
        def concurrent_motion(*values,**keywords):
            result=transfer_global(*values,**keywords)
            if not calls:sources[0,0]=1.3
            calls.append(1)
            return result
        with patch('acoustics.crack_broadband_3d.transfer_global',side_effect=concurrent_motion):
            snapshot=band.evaluate(**args)
        np.testing.assert_array_equal(snapshot['rf_displacement_m'],baseline['rf_displacement_m'])
        self.assertEqual(snapshot['sources_mm'],[[.3,.2,-8.]])

    def test_sampling_and_geometry_guards(self):
        f=np.linspace(1e6,2e6,9)
        with self.assertRaises(ValueError):synthesize(f,np.ones(9),np.ones(9),[0,10])
        with self.assertRaises(ValueError):synthesize(f,np.ones(9),np.ones(9),np.linspace(0,5,101))
        with self.assertRaises(ValueError):synthesize(f,np.ones(9),np.full(9,-1),np.linspace(0,1,101))
        solid=Solid(7850,5920,3240)
        cracks=tuple(prepare(solid,1+i*.1,.75,1e6+i*.1e6,(2,2),tail=20,retain_matrix=False) for i in range(3))
        with self.assertRaises(ValueError):PreparedBand(cracks)
