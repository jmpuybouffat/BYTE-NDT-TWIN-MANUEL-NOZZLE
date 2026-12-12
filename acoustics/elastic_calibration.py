"""Numerical gain law for compatible elastic reference responses.

This module does not generate calibration-reflector responses. Callers must
supply those responses from an identified elastic reference solver. It cannot
validate a procedure, an instrument, or a reference solver merely from metadata.
Raw mechanical waveforms remain unchanged; corrections have separate outputs.
"""
from copy import deepcopy
import math
import numpy as np


def _positive(value, label):
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f'Positive finite {label} required')
    return value


def build_gain_law(references, context, target_displacement_m):
    """Build DAC/TCG knots from same-family reference peaks, in metres.

    ``context`` identifies the probe, materials, spectrum, force normalization
    and path family. Each reference must contain this identical context, an
    explicit solver revision, and an elastic-reference response designation.
    An arbitrary flaw scan or a scalar SDH reading is not a reference response.
    """
    required = {'probe', 'materials', 'spectrum', 'source_normalization', 'path_family'}
    if not required.issubset(context) or any(context[k] is None for k in required):
        raise ValueError('Complete elastic reference context required')
    target = _positive(target_displacement_m, 'target mechanical displacement')
    if len(references) < 2:
        raise ValueError('At least two elastic references required')
    knots = []
    for reference in references:
        if reference.get('response_kind') != 'ELASTIC_CALIBRATION_REFERENCE':
            raise ValueError('Elastic calibration reference required; scalar or flaw RF refused')
        if reference.get('context') != context:
            raise ValueError('Reference context mismatch')
        if not reference.get('solver_revision') or not reference.get('reference_id'):
            raise ValueError('Traceable reference identifier and solver revision required')
        peak = _positive(reference['peak_displacement_m'], 'reference peak')
        path = _positive(reference['path_mm'], 'reference path')
        knots.append({'path_mm': path, 'gain_db': 20*math.log10(target/peak),
                      'reference_id': reference['reference_id'],
                      'solver_revision': reference['solver_revision'],
                      'peak_displacement_m': peak})
    knots.sort(key=lambda knot: knot['path_mm'])
    if any(b['path_mm'] <= a['path_mm'] for a, b in zip(knots, knots[1:])):
        raise ValueError('Distinct increasing reference paths required')
    return {'schema': 'BYTE_NDT_ELASTIC_GAIN_LAW_V1', 'context': deepcopy(context),
            'target_displacement_m': target, 'knots': knots,
            'interpolation': 'LINEAR_DB_IN_EXPLICIT_MODEL_PATH',
            'extrapolation': 'REFUSED', 'instrument_qualification': False}


def apply_gain_law(record, model_path_mm, law, context, transfer_db=0.):
    """Return a corrected copy, never replace RF or relabel metres as %FSH.

    Model path must be provided explicitly for every sample: mixed L/T travel
    times cannot be converted into a unique path by assuming one velocity.
    """
    if law.get('schema') != 'BYTE_NDT_ELASTIC_GAIN_LAW_V1' or context != law.get('context'):
        raise ValueError('Elastic gain-law context mismatch')
    if record.get('elastic_calibration_context') != context:
        raise ValueError('RF provenance context mismatch')
    if record.get('model') not in (
            'FINITE_3D_CRACK_WEDGE_SINGLE_TRANSMISSION_RADIATIVE_PORT_V1',
            'FINITE_3D_CRACK_WEDGE_DIRECT_PLUS_ONE_INNER_REFLECTION_PER_LEG_V1'):
        raise ValueError('Supported mechanical 3D RF required')
    if record.get('calibration_applied') or record.get('elastic_correction'):
        raise ValueError('Already corrected response refused')
    transfer = float(transfer_db)
    if not math.isfinite(transfer) or abs(transfer) > 80:
        raise ValueError('Finite signed transfer within +/-80 dB required')
    paths = np.asarray(model_path_mm, float)
    rf = np.asarray(record['rf_displacement_m'], float)
    envelope = np.asarray(record['envelope_displacement_m'], float)
    time = np.asarray(record['time_us'], float)
    if rf.ndim != 1 or len(rf) < 2 or any(a.shape != rf.shape for a in (paths, envelope, time)):
        raise ValueError('Matching one-dimensional RF, envelope, time and model paths required')
    if not all(np.isfinite(a).all() for a in (rf, envelope, time, paths)) or np.any(envelope < 0) or np.any(np.diff(time) <= 0):
        raise ValueError('Finite signals, nonnegative envelope and increasing time required')
    knots = law['knots']
    lo, hi = knots[0]['path_mm'], knots[-1]['path_mm']
    supported = (paths >= lo) & (paths <= hi)
    gains = np.interp(paths, [k['path_mm'] for k in knots], [k['gain_db'] for k in knots]) + transfer
    factor = 10**(gains/20)
    out = deepcopy(record)
    # None, rather than zero/clipped gain, marks samples outside the DAC range.
    values = lambda array: [float(v) if ok else None for v, ok in zip(array, supported)]
    out['elastic_correction'] = {
        'schema': 'BYTE_NDT_ELASTIC_CORRECTION_V1', 'law': deepcopy(law),
        'signed_transfer_db': transfer, 'supported': supported.tolist(),
        'gain_db': values(gains), 'rf_displacement_m': values(rf*factor),
        'envelope_displacement_m': values(envelope*factor),
        'model_path_mm': paths.tolist(), 'units': 'm',
        'scope': 'NUMERICAL_MECHANICAL_GAIN_ONLY_NO_INSTRUMENT_QUALIFICATION'}
    return out
