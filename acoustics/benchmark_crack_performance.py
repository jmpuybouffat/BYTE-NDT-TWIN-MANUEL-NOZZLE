"""Reproducible timing comparison; no machine-dependent pass/fail threshold."""
import json
import time
import numpy as np
from elastic_interface import Solid
from crack_port import prepare,transfer,spectrum


def run():
    solid=Solid(7850,5920,3240)
    port=prepare(solid,[[199.9,0,-100]],[[2**-.5,0,2**-.5]],[1],[190,0,-90],
                 [2**-.5,0,-2**-.5],[0,1,0],6,3,(32,16),(200,20),False)
    frequencies=np.linspace(2e6,6e6,257)
    start=time.perf_counter()
    reference=np.array([transfer(port,float(f))['displacement_per_force_m_N'] for f in frequencies])
    reference_s=time.perf_counter()-start
    start=time.perf_counter();batched=spectrum(port,frequencies);batched_s=time.perf_counter()-start
    difference=float(np.linalg.norm(reference-batched)/np.linalg.norm(reference))
    if difference>1e-11:raise AssertionError('Batched spectrum does not preserve complex transfer')
    return dict(surface_nodes=len(port['nodes']),frequencies=len(frequencies),reference_loop_s=reference_s,
                batched_s=batched_s,speedup=reference_s/batched_s,relative_spectrum_l2_difference=difference,
                timing_scope='Prepared point-force crack spectrum only; excludes preparation, RF synthesis, UI, finite probe and full converted/reflected model',
                operator_connected=False)

if __name__=='__main__':print(json.dumps(run(),indent=2,allow_nan=False))
