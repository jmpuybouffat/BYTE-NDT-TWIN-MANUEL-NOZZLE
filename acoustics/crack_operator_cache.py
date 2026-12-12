"""Atomic, source-versioned cache of compact finite-crack frequency factors.
Geometry/material/frequency only: probe poses, wedge paths and calibration are
not part of this matrix. A different crack size requires a different cache key.
"""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import shutil
import zipfile
import numpy as np
import scipy
from .elastic_interface import Solid
from .finite_crack_3d import Crack,prepare

_SOURCES=('finite_crack_3d.py','crack_traction_3d.py','spectral_crack_2d.py','elastic_interface.py')
_REVISION=hashlib.sha256(b''.join(Path(__file__).with_name(p).read_bytes() for p in _SOURCES)).hexdigest()


def get_or_prepare(solid,length_mm,width_mm,frequency_hz,orders=(8,8),tail=80.,quadrature_scale=1.,cache_directory=None,persist=True):
    controls=dict(schema='FINITE_CRACK_COMPACT_FACTORS_V1',source_revision=_REVISION,
                  numpy_version=np.__version__,scipy_version=scipy.__version__,
                  density=solid.density,longitudinal=solid.longitudinal,shear=solid.shear,
                  length_mm=length_mm,width_mm=width_mm,frequency_hz=frequency_hz,
                  orders=list(orders),tail=tail,quadrature_scale=quadrature_scale)
    metadata=json.dumps(controls,sort_keys=True)
    key=hashlib.sha256(metadata.encode()).hexdigest()
    directory=Path(cache_directory) if cache_directory is not None else Path(tempfile.gettempdir())/'byte_ndt_crack_operators'
    destination=directory/(key+'.npz')
    if destination.exists():
        try:
            with np.load(destination,allow_pickle=False) as archive:
                if str(archive['metadata'].item())!=metadata:raise ValueError('Cache controls disagree')
                factors=[];seen=[];size=3*int(np.prod(orders))
                for i in range(8):
                    indices=archive['indices_'+str(i)];lu=archive['lu_'+str(i)];pivots=archive['pivots_'+str(i)]
                    if indices.ndim!=1 or indices.dtype.kind not in 'iu' or lu.shape!=(len(indices),len(indices)) or pivots.shape!=(len(indices),) or pivots.dtype.kind not in 'iu' or np.any(pivots<0) or np.any(pivots>=len(indices)) or not np.isfinite(lu).all():
                        raise ValueError('Malformed compact factors')
                    for value in (indices,lu,pivots):value.flags.writeable=False
                    factors.append((indices,lu,pivots));seen.extend(indices.tolist())
                if sorted(seen)!=list(range(size)):raise ValueError('Incomplete factor partition')
            return Crack(solid,float(length_mm),float(width_mm),float(frequency_hz),tuple(orders),float(tail),float(quadrature_scale),None,tuple(factors)),True
        except (ValueError,OSError,KeyError,EOFError,zipfile.BadZipFile):
            pass  # Recompute only this invalid/missing operator, not the band.
    crack=prepare(solid,length_mm,width_mm,frequency_hz,tuple(orders),tail,quadrature_scale,retain_matrix=False)
    if not persist:return crack,False
    directory.mkdir(parents=True,exist_ok=True)
    arrays={'metadata':np.array(metadata)}
    for i,(indices,lu,pivots) in enumerate(crack.factors):
        arrays.update({'indices_'+str(i):indices,'lu_'+str(i):lu,'pivots_'+str(i):pivots})
    # A full broadband wall calculation can need many large operators. Do not
    # fill the host filesystem or discard a valid computed RF for cache space.
    required=sum(value.nbytes for value in arrays.values())+1024*1024
    if shutil.disk_usage(directory).free<required+128*1024*1024:return crack,False
    temporary=None
    try:
        with tempfile.NamedTemporaryFile(dir=directory,suffix='.npz',delete=False) as handle:
            temporary=Path(handle.name);np.savez(handle,**arrays)
        os.replace(temporary,destination)
    except OSError as error:
        if error.errno!=28:raise
    finally:
        if temporary is not None and temporary.exists():temporary.unlink()
    return crack,False
