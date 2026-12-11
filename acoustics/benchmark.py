"""Reproducible declared-material examples; no experimental reference data."""
import json
from pathlib import Path
from elastic_interface import Solid, solve

steel = Solid(7850, 5920, 3240)
aluminium = Solid(2700, 6320, 3130)
cases = []
for target, material in [('free', None), ('aluminium', aluminium)]:
    for mode in ('P', 'SV', 'SH'):
        for angle in (0, 20, 35, 40, 45, 60):
            cases.append(dict(interface=target, **solve(steel, mode, angle, material)))
report = dict(scope='Plane isotropic elastic interface; not connected to nozzle solver',
              experimental_validation=False, materials_SI=dict(steel=vars(steel), aluminium=vars(aluminium)), cases=cases)
Path(__file__).with_name('INTERFACE_BENCHMARK.json').write_text(json.dumps(report, indent=2)+'\n')
print(f'{len(cases)} cases; max energy error {max(abs(c["energy_sum"]-1) for c in cases):.3g}; '
      f'max boundary residual {max(c["boundary_residual"] for c in cases):.3g}')
