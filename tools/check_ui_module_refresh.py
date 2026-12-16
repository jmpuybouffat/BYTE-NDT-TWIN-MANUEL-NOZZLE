"""A warm Streamlit process must replace stale imported UI composition."""
from pathlib import Path
import front_ui
old=front_ui.operator_front
front_ui.operator_front=lambda *args: 'STALE_UI_WITHOUT_V1_PANEL'
namespace={}
# Execute startup imports only, without starting Streamlit widgets/server.
source=Path('app.py').read_text().split('ROOT = Path(__file__).parent',1)[0]
exec(compile(source,'app.py','exec'),namespace)
html=namespace['operator_front'](Path('assets/OUVRIR_TWIN_MANUEL_FR.html').read_text(),Path('assets/MANUEL_TWIN_MANUEL_FR_EN.html').read_text())
assert 'ev1Compute' in html and 'elasticV1Panel' in html
assert namespace['operator_front'] is front_ui.operator_front
print('PASS warm process discards stale imported UI; new V1 panel included')
