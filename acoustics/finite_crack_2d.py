"""Finite open crack, coupled in-plane P/SV Galerkin calculation.
Native arim dimensionless scattering convention (sqrt(lambda_out/r) amplitude).
2D unbounded isotropic host, planar crack invariant in the third direction.
This includes interaction across the finite crack; do NOT add Kirchhoff/GTD
again. No claim of 3D width, SH/skew, wedge or nozzle-wall coupling.
"""
import functools,math
import numpy as np
try:
    from .vendor.arim import finite_crack as core
except ImportError:
    from vendor.arim import finite_crack as core


@functools.lru_cache(maxsize=32)
def _prepared(frequency_hz,length_m,cL,cT,nodes_per_wavelength):
    count=int(math.ceil(length_m*frequency_hz/cL*nodes_per_wavelength))
    if not 4<=count<=300:raise ValueError('Galerkin node count must be between 4 and 300')
    p=.1133407986;h=length_m/(count+2*p)
    nodes=np.arange(count)*h+(h*(.5+p)-length_m/2)
    ax=core.A_x(cT/cL,2*math.pi*frequency_hz/cT,h,count)
    az=core.A_z(cT/cL,2*math.pi*frequency_hz/cT,h,count)
    for array in (nodes,ax,az):array.flags.writeable=False
    return nodes,h,ax,az


def scattering(incident_rad,outgoing_rad,frequency_hz,length_mm,solid,nodes_per_wavelength=20):
    values=(frequency_hz,length_mm,nodes_per_wavelength)
    if not all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and v>0 for v in values):raise ValueError('Positive finite frequency, length and resolution required')
    inc,out=np.broadcast_arrays(np.asarray(incident_rad,float),np.asarray(outgoing_rad,float))
    if not np.isfinite(inc).all() or not np.isfinite(out).all():raise ValueError('Finite angles required')
    if inc.size>10000:raise ValueError('At most 10000 angle pairs per request')
    nodes,h,ax,az=_prepared(float(frequency_hz),float(length_mm*.001),solid.longitudinal,solid.shear,float(nodes_per_wavelength))
    results=[np.empty(inc.size,complex) for _ in range(4)]
    flat_inc=inc.ravel();flat_out=out.ravel()
    # Group equal incident angles, solving the same boundary system once per group.
    for angle in np.unique(flat_inc):
        indices=np.flatnonzero(flat_inc==angle);buffers=[np.zeros(len(indices),complex) for _ in range(4)]
        core.crack_2d_scat_kernel(angle,flat_out[indices],solid.longitudinal,solid.shear,solid.density,frequency_hz,True,True,nodes,h,ax,az,*buffers)
        for target,source in zip(results,buffers):target[indices]=source
    return {mode:result.reshape(inc.shape) for mode,result in zip(('LL','LT','TL','TT'),results)}


def convergence_report(incident_rad,outgoing_rad,frequency_hz,length_mm,solid,
                       resolutions=(20,30,40),tolerance=.01):
    """Numerical acceptance gate, not physical/3D validation.

    Compare complete complex four-mode responses on the same angle samples.
    A near-zero response needs an explicit absolute criterion instead.
    """
    if len(resolutions)<3 or any(b<=a for a,b in zip(resolutions,resolutions[1:])):
        raise ValueError('At least three increasing resolutions required')
    if not math.isfinite(tolerance) or tolerance<=0:raise ValueError('Positive tolerance required')
    vectors=[];errors=[]
    for resolution in resolutions:
        result=scattering(incident_rad,outgoing_rad,frequency_hz,length_mm,solid,resolution)
        vector=np.concatenate([np.atleast_1d(result[k]).ravel() for k in ('LL','LT','TL','TT')])
        if vectors:
            denominator=np.linalg.norm(vector)
            errors.append(float(np.linalg.norm(vector-vectors[-1])/denominator) if denominator>1e-12 else None)
        vectors.append(vector)
    accepted=all(e is not None for e in errors) and errors[-1]<=tolerance and errors[-1]<errors[-2]
    return dict(method='ARIM_FINITE_CRACK_2D_GALERKIN',resolutions=list(resolutions),
                relative_complex_l2_steps=errors,tolerance=tolerance,numerical_gate_passed=accepted,
                approved_for_3d_operator_coupling=False,
                status='NUMERICAL_GATE_PASSED_MAPPING_PENDING' if accepted else 'REFINEMENT_NOT_ACCEPTED_NO_OPERATOR_COUPLING',
                scope='In-plane P/SV finite crack, invariant along edge; no finite 3D width, SH/skew, wedge or nozzle-wall model')
