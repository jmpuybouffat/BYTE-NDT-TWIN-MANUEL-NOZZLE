import json
import unittest
from pathlib import Path
from session_document import CONFIG, refresh_document

TEMPLATE = Path('assets/OUVRIR_TWIN_MANUEL_FR.html').read_text()
BASE = json.loads(CONFIG.search(TEMPLATE).group(1))

class SessionRefresh(unittest.TestCase):
    def cached(self, data):
        return '<old-engine>/*CONFIG_START*/'+json.dumps(data)+'/*CONFIG_END*/'

    def test_unrecorded_old_session_loads_current_engine(self):
        data = json.loads(json.dumps(BASE));data.pop('acoustic_signal',None)
        fresh = refresh_document(self.cached(data),TEMPLATE)
        self.assertIn('broadbandLivePanel',fresh)
        config = json.loads(CONFIG.search(fresh).group(1))
        self.assertEqual(config['acoustic_signal']['mode'],'BROADBAND_DIRECT')
        self.assertEqual(config['geometry'],data['geometry'])
        self.assertNotIn('<old-engine>',fresh)

    def test_recorded_case_and_profile_retained(self):
        data = json.loads(json.dumps(BASE));data.pop('acoustic_signal',None)
        data['manual_scan']={'samples':[{'id':i} for i in range(6)]}
        data['calibration_session']={'id':'saved-profile'}
        config=json.loads(CONFIG.search(refresh_document(self.cached(data),TEMPLATE)).group(1))
        self.assertEqual(config['manual_scan'],data['manual_scan'])
        self.assertEqual(config['calibration_session'],data['calibration_session'])
        self.assertEqual(config['acoustic_signal']['mode'],'LEGACY_MONOCHROMATIC')

    def test_explicit_mode_and_escaped_text_retained(self):
        data=json.loads(json.dumps(BASE));data['note']='</script><script>do not execute</script>'
        fresh=refresh_document(self.cached(data),TEMPLATE)
        config=json.loads(CONFIG.search(fresh).group(1))
        self.assertEqual(config['note'],data['note'])
        self.assertEqual(config['acoustic_signal'],data['acoustic_signal'])
        self.assertNotIn(data['note'],fresh)

if __name__=='__main__':unittest.main()
