"""Refresh an old cached engine from current assets while retaining JSON context."""
import json
import re

CONFIG = re.compile(r'/\*CONFIG_START\*/(.*?)/\*CONFIG_END\*/', re.S)


def refresh_document(cached_html, template_html):
    match = CONFIG.search(cached_html)
    if not match:
        raise ValueError('Cached examination configuration missing')
    data = json.loads(match.group(1))
    if not isinstance(data, dict):
        raise ValueError('Cached examination configuration must be an object')
    if 'acoustic_signal' not in data:
        # Do not silently change a calibrated or recorded historical case.
        historical = bool(data.get('calibration_session') or
                          data.get('manual_scan', {}).get('samples'))
        data['acoustic_signal'] = {
            'mode': 'LEGACY_MONOCHROMATIC' if historical else 'BROADBAND_DIRECT',
            'amplitude_bandwidth_fraction': .5,
        }
    encoded = json.dumps(data, ensure_ascii=True, allow_nan=False).replace('<', '\\u003c')
    updated, count = CONFIG.subn(lambda _: '/*CONFIG_START*/'+encoded+'/*CONFIG_END*/', template_html, count=1)
    if count != 1:
        raise ValueError('Current engine configuration missing')
    return updated
