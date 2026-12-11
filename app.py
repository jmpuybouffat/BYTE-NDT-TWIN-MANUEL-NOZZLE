"""Dedicated manual nozzle twin; browser-side scanning and bilingual guides."""
from pathlib import Path
import json
import math
import hmac
import re
import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).parent
st.set_page_config(page_title='BYTE NDT · Twin manuel nozzle', layout='wide')

def T(fr, en):
    return fr if st.session_state.get('manual_lang', 'FR') == 'FR' else en

def compose(lang, payload=None):
    html = (ROOT / 'assets' / f'OUVRIR_TWIN_MANUEL_{lang}.html').read_text(encoding='utf-8')
    if payload is not None:
        data = json.loads(json.dumps(payload))
        if not isinstance(data, dict) or not isinstance(data.get('geometry'), dict) or not isinstance(data.get('indications'), list) or not isinstance(data.get('scan_plan'), dict):
            raise ValueError(T('JSON complet du twin nozzle requis.', 'Complete nozzle twin JSON required.'))
        g = data['geometry']
        for name in ['main_OD_mm', 'main_thickness_mm', 'main_length_mm', 'nozzle_OD_mm', 'nozzle_thickness_mm', 'nozzle_length_mm', 'axis_angle_deg', 'offset_mm']:
            value = g.get(name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError(T('Dimension numérique manquante ou invalide : ', 'Missing or invalid numeric dimension: ') + name)
        if not (g['main_OD_mm'] > 2 * g['main_thickness_mm'] > 0 and g['nozzle_OD_mm'] > 2 * g['nozzle_thickness_mm'] > 0 and g['main_length_mm'] > 0 and g['nozzle_length_mm'] > 0 and 0 < g['axis_angle_deg'] <= 90):
            raise ValueError(T('Géométrie du nozzle invalide.', 'Invalid nozzle geometry.'))
        plan = data['scan_plan']
        if not all(isinstance(plan.get(k), (int, float)) and math.isfinite(plan[k]) for k in ['azimuth_start_deg', 'azimuth_end_deg', 'z_start_mm', 'z_end_mm', 'beam_heading_deg']):
            raise ValueError(T('Bornes et orientation du plan requises.', 'Plan bounds and heading required.'))
        if not all(isinstance(d, dict) for d in data['indications']):
            raise ValueError(T('Liste des indications invalide.', 'Invalid indication list.'))
        if str(data.get('acquisition', '')).startswith('PHASED_ARRAY'):
            raise ValueError(T('Cette application concerne le contrôle manuel, pas le PA.', 'This application is for manual UT, not PA.'))
        data['language'] = lang
        data['manual_resume'] = True
        encoded = json.dumps(data, ensure_ascii=True, allow_nan=False).replace('<', '\\u003c')
        html, replacements = re.subn(r'/\*CONFIG_START\*/.*?/\*CONFIG_END\*/', lambda _: '/*CONFIG_START*/' + encoded + '/*CONFIG_END*/', html, count=1, flags=re.S)
        if replacements != 1:
            raise ValueError('Application configuration marker missing')
    return html

# Optional shared access password configured by the account owner, never in Git.
try:
    access_password = st.secrets.get('manual_access_password', '')
except (FileNotFoundError, KeyError):
    access_password = ''
if access_password and not st.session_state.get('manual_authenticated', False):
    st.title('BYTE NDT · Accès sur demande / Access on request')
    with st.form('manual_access'):
        entered = st.text_input('Mot de passe / Password', type='password')
        login = st.form_submit_button('Ouvrir / Open')
    if login:
        if hmac.compare_digest(str(entered), str(access_password)):
            st.session_state.manual_authenticated = True
            st.rerun()
        st.error('Accès refusé / Access denied')
    st.stop()

def render_html(html, height):
    if callable(getattr(st, 'iframe', None)):
        return st.iframe(html, height=height, width='stretch')
    return components.html(html, height=height, scrolling=True)

if 'manual_lang' not in st.session_state:
    st.session_state.manual_lang = 'FR'
if 'manual_html' not in st.session_state:
    st.session_state.manual_html = compose(st.session_state.manual_lang)
st.title('BYTE NDT · Twin manuel nozzle / Manual nozzle twin')
st.caption(T('Formation et exécution numérique d’un examen manuel · édition de revue · PA séparé.', 'Training and numerical execution of a manual examination · review edition · PA separate.'))
with st.expander(T('Langue et reprise d’un dossier JSON', 'Language and JSON examination recovery')):
    st.info(T('Sauvegardez le JSON dans le twin avant de charger un dossier ou de changer de langue : ces actions relancent la vue. Les gestes de scan restent dans le navigateur.', 'Save JSON inside the twin before loading a dossier or changing language: these actions restart the view. Scan interactions stay in the browser.'))
    with st.form('manual_load_form'):
        language = st.radio('Langue / Language', ['FR', 'EN'], horizontal=True, index=0 if st.session_state.manual_lang == 'FR' else 1)
        uploaded = st.file_uploader(T('Dossier JSON complet (32 Mo maximum)', 'Complete examination JSON (32 MB maximum)'), type=['json'])
        apply = st.form_submit_button(T('Ouvrir cette langue / reprendre ce dossier', 'Open language / resume this dossier'))
    if apply:
        try:
            if uploaded is not None:
                if uploaded.size > 32 * 1024 * 1024:
                    raise ValueError('JSON > 32 MB')
                payload = json.loads(uploaded.getvalue().decode('utf-8-sig'))
            else:
                payload = None
            rendered = compose(language, payload)
            st.session_state.manual_lang = language
            st.session_state.manual_html = rendered
            st.rerun()
        except (ValueError, UnicodeError, OSError) as exc:
            st.error(str(exc))
render_html(st.session_state.manual_html, height=1150)
st.subheader(T('Manuels et dossier de partage', 'Guides and sharing package'))
for filename, label in [
    ('MANUEL_TWIN_MANUEL_FR_EN.html', T('Manuel formation / ingénierie — FR + EN', 'Training / engineering guide — FR + EN')),
    ('ORGANISATION_3_APPLIS_FR_EN.html', T('Organisation des trois applications — FR + EN', 'Three-application structure — FR + EN')),
    ('GUIDE_FABIEN_RV_FR_EN.html', T('Guide technique RV pour Fabien — FR + EN', 'Fabien VR integration guide — FR + EN')),
]:
    with st.expander(label):
        text = (ROOT / 'assets' / filename).read_text(encoding='utf-8')
        st.download_button(T('Télécharger ce manuel HTML', 'Download this HTML guide'), text, file_name=filename, mime='text/html', on_click='ignore', key=filename)
        render_html(text, height=700)
st.caption(T('Cette entrée ne publie pas les exports d’examen dans le dépôt. Un mot de passe partagé peut être configuré ; il ne remplace pas les droits individuels et la séparation des dossiers industriels. Configurer un hébergement adapté avant d’y charger des données confidentielles.', 'This entry does not publish examination exports to the repository. A shared password can be configured; it does not replace individual permissions and industrial-dossier separation. Configure suitable hosting before loading confidential data.'))
