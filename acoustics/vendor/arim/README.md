# Finite elastic crack candidate — provenance and acceptance state

Source: https://github.com/ndtatbristol/arim at commit
`0cee9de26ae995ca80e00bc67801ffb3b1188e44`.
Files: `src/arim/_scat_crack.py`, `src/arim/scat.py`,
`tests/test_scat.py`. License: MIT, reproduced in LICENSE.txt.
Original Bristol numerical formulation is attributed upstream to Alexander
Velichko and Paul D. Wilcox; Python implementation to Nicolas Budyn.

The adapted kernel removes Numba/ctypes callbacks, uses Python-callable complex
SciPy quadrature, and evaluates the small-argument spherical-Bessel basis with
its convergent series to avoid cancellation. Native arim polarization and
normalization conventions are retained. The wrapper reports LL/LT/TL/TT of a
finite in-plane 2D crack, not a 3D rectangular flaw. Returned scattering values
are native dimensionless coefficients with a sqrt(lambda_out/r) far-field law.
Their port/polarization/phase mapping must be checked before operator use.

`MATLAB_REFERENCE.json` contains the numeric comparison arrays from the pinned
upstream test. They cite the original MATLAB NDT library commit
`eb8192a2b54613d0c2f0f79be09ca166bb8d935c`. The T-incident conventions require
a minus sign for TL and TT when comparing with those arrays, as documented
upstream. Matrix reference tolerance is 1e-5; rounded scattering arrays 1e-3.

## Blocking result

External-array reproduction, mode reciprocity, symmetry and size/frequency
scaling pass. However, the actual 6 mm / 4 MHz declared-steel check at three
sampled angle pairs does not meet the 1% complex refinement gate. Increasing
resolution from 20 to 30 to 40 nodes per L wavelength changes the complex vector
by about 3.43% and 4.96%. This is not accepted as a converged operator model.
The wrapper explicitly returns `approved_for_3d_operator_coupling=False`.
No claim is made that reproducing the upstream MATLAB arrays validates the
3D nozzle or the finite-crack solution at all resolutions/materials.

A separate analytical `crack_tip_2d` candidate exists in arim.scat and cites
Ogilvy & Temple (1983), doi:10.1016/0041-624X(83)90058-6. The pinned upstream test
contains the explicit TODO "add test 'crack_tip' once properly implemented" and
excludes that model from its scattering-object fixture. It was inspected but
has NOT been copied into this product as a verified GTD L/T solver.

This directory is a calculation/verification candidate only. It is not imported
by the operator worker, does not alter recorded RF and does not create another
presentation or research UI tab. The remaining work is numerical convergence,
finite-width/polarization/phase normalization and source/reception coupling.
