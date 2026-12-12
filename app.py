"""Dedicated manual nozzle twin; browser-side scanning and bilingual guides."""
from pathlib import Path
import json
import math
import hmac
import hashlib
from session_document import refresh_document
import re
import streamlit as st
import streamlit.components.v1 as components
from front_ui import operator_front
from guide_view import embedded_guide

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
asset_documents = {lang: (ROOT / 'assets' / f'OUVRIR_TWIN_MANUEL_{lang}.html').read_text(encoding='utf-8') for lang in ('FR', 'EN')}
asset_revision = hashlib.sha256((asset_documents['FR'] + asset_documents['EN']).encode()).hexdigest()
if 'manual_html' not in st.session_state:
    st.session_state.manual_html = compose(st.session_state.manual_lang)
elif st.session_state.get('manual_asset_revision') != asset_revision:
    # Session state may survive code updates. Retain the JSON, never stale engine code.
    st.session_state.manual_html = refresh_document(st.session_state.manual_html, asset_documents[st.session_state.manual_lang])
st.session_state.manual_asset_revision = asset_revision
st.title('BYTE NDT · Twin manuel nozzle / Manual nozzle twin')
st.caption('Version du moteur / Engine version : RF direct R01 · ' + asset_revision[:8])
# Direct browser download, outside the ChatGPT document preview.
@st.cache_resource(show_spinner=False)
def preparation_package_bytes(path, modified_ns):
    return Path(path).read_bytes()

package_path = ROOT / 'assets' / 'BYTE_NDT_PACKAGE_PREPARATION_FR_EN.zip'
if package_path.is_file():
    st.download_button(
        'Télécharger le package FR/EN — ZIP / Download FR/EN package',
        preparation_package_bytes(str(package_path), package_path.stat().st_mtime_ns),
        file_name='BYTE_NDT_TWIN_PACKAGE_FR_EN_2026-12-12.zip',
        mime='application/zip', on_click='ignore', key='download_preparation_package',
    )
    st.caption('Version de préparation · PDF, PowerPoint, vidéos et cas synthétique. Après téléchargement : Extraire tout → START_FR_EN.html. / Preparation edition: PDF, PowerPoint, videos and synthetic case. Extract all → START_FR_EN.html.')
st.markdown('**Formation et étude d’un cas de contrôle manuel ultrasonore d’un piquage (nozzle).** Préparer l’examen, faire varier les indications, apprendre le geste de palpage, relire les relevés et établir le rapport.  \n**Training and case study of manual ultrasonic nozzle inspection.** Prepare the examination, vary indications, practise probe motion, review recorded points and produce the report.')
with st.expander('Pour les formateurs : création de twins adaptés à vos thèmes / For trainers: tailored training twins'):
    st.markdown('**Un service de création de cas de formation sur demande.** À partir de vos pièces, plans et objectifs pédagogiques, nous étudions un twin avec scénarios, indications et variantes, gestes à travailler, relecture et rapport. Le périmètre acoustique et le raccordement RV sont précisés avec vous.  \n**A service for developing training cases on request.** Starting from your specimens, drawings and learning objectives, we scope a twin with scenarios, indications and variants, practical probe exercises, review and reporting. Acoustic scope and VR integration are agreed with you.')
with st.expander('Reprendre un dossier JSON / Resume an examination JSON'):
    st.info(T('Sauvegardez le JSON avant de charger un autre dossier. Le choix Français / English est direct dans la barre du twin et conserve le travail en cours.', 'Save JSON before loading another dossier. Français / English switches directly in the twin toolbar and retains current work.'))
    with st.form('manual_load_form'):
        uploaded = st.file_uploader(T('Dossier JSON complet (32 Mo maximum)', 'Complete examination JSON (32 MB maximum)'), type=['json'])
        apply = st.form_submit_button('Reprendre ce dossier / Resume this dossier')
    if apply:
        try:
            if uploaded is not None:
                if uploaded.size > 32 * 1024 * 1024:
                    raise ValueError('JSON > 32 MB')
                payload = json.loads(uploaded.getvalue().decode('utf-8-sig'))
            else:
                payload = None
            language = payload.get('language', st.session_state.manual_lang) if isinstance(payload, dict) else st.session_state.manual_lang
            language = language if language in ['FR','EN'] else 'FR'
            rendered = compose(language, payload)
            st.session_state.manual_lang = language
            st.session_state.manual_html = rendered
            st.rerun()
        except (ValueError, UnicodeError, OSError) as exc:
            st.error(str(exc))
manual_text = (ROOT / 'assets' / 'MANUEL_TWIN_MANUEL_FR_EN.html').read_text(encoding='utf-8')
render_html(operator_front(st.session_state.manual_html, manual_text, (ROOT / 'assets' / 'FICHES_ACOUSTIQUE_FR_EN.html').read_text(encoding='utf-8')), height=1100)
with st.expander('Recherche acoustique — références et signal RF / Acoustic research — references and RF signal'):
    scalar_tab, elastic_tab, crack_tab, gtd_tab = st.tabs(['RF direct scalaire / Scalar direct RF', 'Référence SDH élastique / Elastic SDH reference', 'Indication du dossier — élastique / Dossier indication — elastic', 'Ombre et GTD — SH / Shadow and GTD — SH'])
    with scalar_tab:
        from acoustic_workbench import render as render_acoustic_research
        render_acoustic_research()
    with elastic_tab:
        render_html((ROOT / 'assets' / 'REFERENCE_SDH_ELASTIQUE_FR_EN.html').read_text(encoding='utf-8'), height=1150)
    with crack_tab:
        from elastic_workbench import render as render_elastic_crack
        render_elastic_crack(st.session_state.manual_html)
    with gtd_tab:
        render_html((ROOT / 'assets' / 'REFERENCE_GTD_SH_FR_EN.html').read_text(encoding='utf-8'), height=1150)
st.subheader('Manuels et dossier de partage / Guides and sharing package')
with st.expander('Support mathématique de la propagation — FR/EN / Propagation mathematics — FR/EN'):
    st.markdown((ROOT / 'SUPPORT_MATHEMATIQUE_PROPAGATION_FR_EN.md').read_text(encoding='utf-8'))
    st.download_button('Télécharger le support mathématique / Download mathematical notes', (ROOT / 'SUPPORT_MATHEMATIQUE_PROPAGATION_FR_EN.md').read_text(encoding='utf-8'), file_name='SUPPORT_MATHEMATIQUE_PROPAGATION_FR_EN.md', mime='text/markdown', on_click='ignore')
st.download_button('Consignes d’essais RV pour Fabien — FR/EN / VR test instructions — FR/EN', (ROOT / 'ESSAIS_RV_FABIEN_FR_EN.md').read_text(encoding='utf-8'), file_name='ESSAIS_RV_FABIEN_FR_EN.md', mime='text/markdown', on_click='ignore')
st.download_button('Fiches pédagogiques — PowerPoint FR/EN / Teaching slides — PowerPoint FR/EN', (ROOT / 'assets' / 'FICHES_ACOUSTIQUE_FR_EN.pptx').read_bytes(), file_name='BYTE_NDT_FICHES_ACOUSTIQUE_FR_EN.pptx', mime='application/vnd.openxmlformats-officedocument.presentationml.presentation', on_click='ignore')
for filename, label in [
    ('MANUEL_TWIN_MANUEL_FR_EN.html', 'Mode d’emploi formation / étude de cas — Français + English'),
    ('ORGANISATION_3_APPLIS_FR_EN.html', 'Organisation des applications / Application structure — FR + EN'),
    ('GUIDE_FABIEN_RV_FR_EN.html', 'Guide RV pour Fabien / Fabien VR guide — FR + EN'),
]:
    with st.expander(label):
        text = (ROOT / 'assets' / filename).read_text(encoding='utf-8')
        st.download_button('Télécharger / Download — HTML', text, file_name=filename, mime='text/html', on_click='ignore', key=filename)
        render_html(embedded_guide(text), height=700)
st.caption(T('Cette entrée ne publie pas les exports d’examen dans le dépôt. Un mot de passe partagé peut être configuré ; il ne remplace pas les droits individuels et la séparation des dossiers industriels. Configurer un hébergement adapté avant d’y charger des données confidentielles.', 'This entry does not publish examination exports to the repository. A shared password can be configured; it does not replace individual permissions and industrial-dossier separation. Configure suitable hosting before loading confidential data.'))
