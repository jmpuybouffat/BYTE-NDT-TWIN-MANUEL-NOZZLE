"""Dedicated manual nozzle twin; browser-side scanning and bilingual guides."""
from pathlib import Path
import json
import math
import hmac
import hashlib
import copy
from session_document import refresh_document
from examination_archive import unpack as unpack_examination,pack as pack_examination
import re
import streamlit as st
import streamlit.components.v1 as components
# Streamlit reruns this file after deployment but may retain imported modules.
# Reload UI composition so a new server checkbox cannot point to an older UI.
# Browser dossier identity still prevents destructive mid-exam iframe reloads.
import importlib
import front_ui
operator_front = importlib.reload(front_ui).operator_front
from guide_view import embedded_guide
import elastic_operator as acoustic_engine

ROOT = Path(__file__).parent
st.set_page_config(page_title='BYTE NDT · Twin manuel nozzle', layout='wide')

def T(fr, en):
    return fr if st.session_state.get('manual_lang', 'FR') == 'FR' else en

def compose(lang, payload=None):
    html = (ROOT / 'assets' / f'OUVRIR_TWIN_MANUEL_{lang}.html').read_text(encoding='utf-8')
    if payload is not None:
        data = unpack_examination(copy.deepcopy(payload))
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
        encoded = json.dumps(pack_examination(data), ensure_ascii=True, allow_nan=False,separators=(',',':')).replace('<', '\\u003c')
        html, replacements = re.subn(r'/\*CONFIG_START\*/.*?/\*CONFIG_END\*/', lambda _: '/*CONFIG_START*/' + encoded + '/*CONFIG_END*/', html, count=1, flags=re.S)
        if replacements != 1:
            raise ValueError('Application configuration marker missing')
        if isinstance(data.get('manual_scan'),dict) and data['manual_scan'].get('samples'):
            html=html.replace('</body>',"<script>window.addEventListener('load',()=>BYTE_NDT.manualWorkflow.show('report'));</script></body>")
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
st.caption(('RF 3D avec sabot — validation / Wedge-coupled 3D RF — validation · ' if st.session_state.get('elastic_operator_active') else 'Version du moteur / Engine version : RF direct R01 · ') + asset_revision[:8])
# Direct browser download, outside the ChatGPT document preview.
@st.cache_resource(show_spinner=False)
def preparation_package_bytes(path, modified_ns):
    return Path(path).read_bytes()

package_path = ROOT / 'assets' / 'BYTE_NDT_FORMATION_FR_EN.zip'
if package_path.is_file():
    st.download_button(
        'Télécharger la prise en main du palpage guidé — FR/EN ZIP / Download guided-scan instructions',
        preparation_package_bytes(str(package_path), package_path.stat().st_mtime_ns),
        file_name='BYTE_NDT_GUIDED_SCAN_FR_EN.zip',
        mime='application/zip', on_click='ignore', key='download_preparation_package',
    )
    st.caption('Cas de soudure guidé · notices DOCX FR et EN séparées, PDF, PowerPoint de conférence, vidéos du geste souris et trois points enregistrés. Extraire tout → START_FR_EN.html. / Guided weld case: separate FR and EN DOCX instructions, PDFs, conference slides, mouse-operation videos and three saved points. Extract all → START_FR_EN.html.')
st.markdown('**Formation et étude d’un cas de contrôle manuel ultrasonore d’un piquage (nozzle).** Préparer l’examen, faire varier les indications, apprendre le geste de palpage, relire les relevés et établir le rapport.  \n**Training and case study of manual ultrasonic nozzle inspection.** Prepare the examination, vary indications, practise probe motion, review recorded points and produce the report.')
with st.expander('Pour les formateurs : création de twins adaptés à vos thèmes / For trainers: tailored training twins'):
    st.markdown('**Un service de création de cas de formation sur demande.** À partir de vos pièces, plans et objectifs pédagogiques, nous étudions un twin avec scénarios, indications et variantes, gestes à travailler, relecture et rapport. Le périmètre acoustique et le raccordement RV sont précisés avec vous.  \n**A service for developing training cases on request.** Starting from your specimens, drawings and learning objectives, we scope a twin with scenarios, indications and variants, practical probe exercises, review and reporting. Acoustic scope and VR integration are agreed with you.')
demo_requested=st.button('Ouvrir le cas de test — RF et profil SDH / Open test case — RF and SDH profile',key='open_calibrated_demo')
weld_demo_requested=st.button('Ouvrir le cas soudure — vue et palpage guidé / Open weld case — view and guided scan',key='open_weld_guidance_demo')
st.caption('Cas numérique de recherche, avec brut et correction enregistrés. Sauvegarder votre dossier avant de changer de cas. / Numerical research case with saved raw RF and correction. Save your examination before changing case.')
with st.expander('Reprendre un dossier JSON / Resume an examination JSON'):
    st.info(T('Sauvegardez le JSON avant de charger un autre dossier. Le choix Français / English est direct dans la barre du twin et conserve le travail en cours.', 'Save JSON before loading another dossier. Français / English switches directly in the twin toolbar and retains current work.'))
    with st.form('manual_load_form'):
        uploaded = st.file_uploader(T('Dossier JSON complet (32 Mo maximum)', 'Complete examination JSON (32 MB maximum)'), type=['json'])
        apply = st.form_submit_button('Reprendre ce dossier / Resume this dossier')
    if apply or demo_requested or weld_demo_requested:
        try:
            if weld_demo_requested:
                payload=json.loads((ROOT/'assets'/'BYTE_NDT_WELD_GUIDANCE_DEMO.json').read_text())
            elif demo_requested:
                payload=json.loads((ROOT/'assets'/'BYTE_NDT_MANUAL_CALIBRATED_DEMO.json').read_text())
            elif uploaded is not None:
                if uploaded.size > 32 * 1024 * 1024:
                    raise ValueError('JSON > 32 MB')
                payload = json.loads(uploaded.getvalue().decode('utf-8-sig'))
            else:
                payload = None
            if isinstance(payload,dict):payload=unpack_examination(payload)
            language = payload.get('language', st.session_state.manual_lang) if isinstance(payload, dict) else st.session_state.manual_lang
            language = language if language in ['FR','EN'] else 'FR'
            rendered = compose(language, payload)
            if weld_demo_requested:rendered=rendered.replace('</body>',"<script>window.addEventListener('load',()=>BYTE_NDT.manualWorkflow.show('prepare'));</script></body>")
            saved_physical=payload.get('elastic_3d_configuration',{}) if isinstance(payload,dict) else {}
            if not isinstance(saved_physical,dict) or not isinstance(saved_physical.get('active',False),bool):
                raise ValueError('Configuration 3D invalide / Invalid 3D configuration')
            if saved_physical.get('active'):
                restored_settings={}
                for name,key,lower,upper in [('steel_density','elastic_steel_rho',100,30000),('steel_longitudinal','elastic_steel_vl',500,20000),('wedge_density','elastic_wedge_rho',100,30000),('wedge_longitudinal','elastic_wedge_vl',500,15000),('wedge_shear','elastic_wedge_vt',100,10000),('wedge_source_height','elastic_wedge_height',.5,100)]:
                    value=saved_physical.get(name)
                    if not isinstance(value,(int,float)) or isinstance(value,bool) or not math.isfinite(value) or not lower<=value<=upper:
                        raise ValueError('Configuration 3D invalide / Invalid 3D configuration: '+name)
                    restored_settings[key]=float(value)
                include_wall=saved_physical.get('inner_wall_reflection',False)
                if not isinstance(include_wall,bool):raise ValueError('Sélection de réflexion invalide / Invalid reflection selection')
                v1_mode=saved_physical.get('v1_elastic',False)
                if not isinstance(v1_mode,bool):raise ValueError('Invalid elastic V1 selection')
                restored_settings['elastic_v1']=v1_mode
                restored_settings['elastic_inner_wall_reflection']=include_wall
                wall_count=saved_physical.get('wall_reflection_count',1)
                if type(wall_count) is not int or wall_count not in (1,3):raise ValueError('Invalid reflected path family')
                restored_settings['elastic_wall_reflection_count']=wall_count
                aperture=saved_physical.get('source_aperture','POINT')
                if aperture not in ('POINT','RECTANGULAR'):raise ValueError('Invalid source aperture')
                restored_settings['elastic_source_aperture']=aperture
                for name,key in [('aperture_width_mm','elastic_aperture_width'),('aperture_height_mm','elastic_aperture_height')]:
                    value=saved_physical.get(name,6.)
                    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not .1<=value<=30:raise ValueError('Invalid aperture size')
                    restored_settings[key]=float(value)
                order=saved_physical.get('aperture_order',5)
                if type(order) is not int or order not in (3,5,9):raise ValueError('Invalid aperture quadrature')
                restored_settings['elastic_aperture_order']=order
                st.session_state.update(restored_settings)
                st.session_state.elastic_operator_active=True
            else:
                st.session_state.elastic_v1=False
                st.session_state.elastic_operator_active=False
                st.session_state.elastic_inner_wall_reflection=False
            st.session_state.manual_lang = language
            st.session_state.manual_html = rendered
            st.rerun()
        except (ValueError, UnicodeError, OSError) as exc:
            st.error(str(exc))
manual_text = (ROOT / 'assets' / 'MANUEL_TWIN_MANUEL_FR_EN.html').read_text(encoding='utf-8')
# Apply browser activation on a new full run, before widget creation.
if st.session_state.pop('enable_elastic_v1_pending',False):
    st.session_state.elastic_operator_active=True
    st.session_state.elastic_v1=True
with st.expander('Moteur 3D avec sabot — validation / 3D wedge engine — validation'):
    elastic_active=st.checkbox('Activer le RF 3D avec sabot / Enable wedge-coupled 3D RF',value=False,key='elastic_operator_active')
    inner_wall_reflection=st.checkbox('Inclure une famille de trajets réfléchis (validation) / Include a reflected-path family (validation)',value=False,key='elastic_inner_wall_reflection',disabled=not elastic_active)
    wall_reflection_count=st.selectbox('Famille réfléchie par trajet sonde–indication / Reflected family per probe–flaw leg',options=[1,3],format_func=lambda n: '1 réflexion intérieure — 1 skip / 1 inner reflection — 1 skip' if n==1 else '3 réflexions intérieur/extérieur/intérieur — 2 skips / 3 inner/outer/inner reflections — 2 skips',key='elastic_wall_reflection_count',disabled=not elastic_active or not inner_wall_reflection)
    v1_elastic=st.checkbox('V1 : RF élastique avec sabot — recherche / V1: elastic wedge RF — research',value=False,key='elastic_v1',disabled=not elastic_active)
    st.caption('Source mécanique effective, contact idéal, sans étalonnage instrument. / Effective mechanical source, ideal contact, no instrument calibration.')
    source_aperture=st.selectbox('Source mécanique / Mechanical source',options=['POINT','RECTANGULAR'],key='elastic_source_aperture')
    aperture_width=st.number_input('Largeur ouverture mécanique / Mechanical aperture width (mm)',min_value=.1,max_value=30.,value=6.,key='elastic_aperture_width')
    aperture_height=st.number_input('Hauteur ouverture mécanique / Mechanical aperture height (mm)',min_value=.1,max_value=30.,value=6.,key='elastic_aperture_height')
    aperture_order=st.selectbox('Quadrature par axe / Quadrature per axis',options=[3,5,9],index=1,key='elastic_aperture_order')
    if source_aperture=='RECTANGULAR':
        st.caption('Ouverture uniforme de forces internes cohérentes, force totale 1 N. Ni piston piézoélectrique ni modèle multi-gaussien. Contrôler la convergence 3/5/9 ; davantage de trajets augmentent le temps de calcul. / Uniform coherent internal-force aperture, total force 1 N. Neither a piezoelectric piston nor a multi-Gaussian model. Check 3/5/9 convergence; additional rays increase calculation time.')
    if inner_wall_reflection:
        st.caption('Le RF additionne le trajet direct et la seule famille choisie, avec conversions L/T et phase. En double skip, les familles à une et deux réflexions sont omises. Cylindre principal homogène, sans écho de fond seul ni jonction ; aucune preuve de couverture. Calcul de validation lent, surtout à froid. / RF combines the direct path and only the selected reflected family, including L/T conversion and phase. Double skip omits one/two-reflection families. Homogeneous main cylinder, no bare backwall echo or junction; no coverage proof. Slow validation calculation, especially with a cold cache.')
    demo_path=ROOT/'assets'/'BYTE_NDT_MANUAL_3D_DEMO.json'
    if demo_path.exists():
        st.download_button('JSON de démonstration — 4 captures RF 3D / Demo JSON — 4 saved 3D RF records',demo_path.read_bytes(),file_name=demo_path.name,mime='application/json')
    calibrated_demo_path=ROOT/'assets'/'BYTE_NDT_MANUAL_CALIBRATED_DEMO.json'
    if calibrated_demo_path.exists():
        st.download_button('JSON avec profil SDH numérique appliqué / JSON with applied numerical SDH profile',calibrated_demo_path.read_bytes(),file_name=calibrated_demo_path.name,mime='application/json')
    wall_demo_path=ROOT/'assets'/'BYTE_NDT_MANUAL_WALL_3D_DEMO.json'
    if wall_demo_path.exists():
        st.download_button('JSON avec réflexions — indication 1 × 0,75 mm / Reflected-path JSON — 1 × 0.75 mm flaw',wall_demo_path.read_bytes(),file_name=wall_demo_path.name,mime='application/json')
    col1,col2=st.columns(2)
    with col1:
        steel_density=st.number_input('Acier ρ / Steel density (kg/m³)',min_value=100.,max_value=30000.,value=7850.,key='elastic_steel_rho')
        steel_vl=st.number_input('Acier VL / Steel VL (m/s)',min_value=500.,max_value=20000.,value=5920.,key='elastic_steel_vl')
        wedge_height=st.number_input('Hauteur source dans sabot / Wedge source height (mm)',min_value=.5,max_value=100.,value=8.,key='elastic_wedge_height')
    with col2:
        wedge_density=st.number_input('Sabot ρ — exemple / Wedge density — example (kg/m³)',min_value=100.,max_value=30000.,value=1050.,key='elastic_wedge_rho')
        wedge_vl=st.number_input('Sabot VL — hypothèse / Wedge VL — hypothesis (m/s)',min_value=500.,max_value=15000.,value=2362.2,key='elastic_wedge_vl')
        wedge_vt=st.number_input('Sabot VT — exemple / Wedge VT — example (m/s)',min_value=100.,max_value=10000.,value=1100.,key='elastic_wedge_vt')
elastic_configuration=dict(active=elastic_active,steel_density=steel_density,steel_longitudinal=steel_vl,
                           wedge_density=wedge_density,wedge_longitudinal=wedge_vl,wedge_shear=wedge_vt,wedge_source_height=wedge_height,inner_wall_reflection=inner_wall_reflection,wall_reflection_count=wall_reflection_count)
elastic_configuration.update(v1_elastic=v1_elastic,source_aperture=source_aperture,aperture_width_mm=aperture_width,aperture_height_mm=aperture_height,aperture_order=aperture_order)
elastic_configuration['front_revision']=hashlib.sha256((ROOT/'front_ui.py').read_bytes()+b''.join((ROOT/'engine'/name).read_bytes() for name in ['elastic_operator_ui.js','elastic_transaction.js','elastic_section.js','elastic_comparison.js','elastic_calibration_ui.js','v1_elastic_ui.js'])).hexdigest()
elastic_configuration['engine_revision']=hashlib.sha256((ROOT/'elastic_operator.py').read_bytes()+b''.join(p.read_bytes() for p in sorted((ROOT/'acoustics').glob('*.py')))+b''.join((ROOT/name).read_bytes() for name in ('tube_access.py','nozzle_domain.py','coverage_geometry.py'))).hexdigest()
physical_operator=components.declare_component('byte_ndt_physical_operator',path=str(ROOT/'elastic_component'))
def rerun_physical_operator():
    try:
        st.rerun(scope='fragment')
    except st.errors.StreamlitAPIException:
        st.rerun()


@st.fragment
def render_physical_operator(html,configuration):
    revision=hashlib.sha256(html.encode()).hexdigest()
    send_document=st.session_state.get('physical_document_revision')!=revision or st.session_state.pop('physical_force_document',False)
    if send_document:st.session_state.physical_document_revision=revision
    # The browser owns unsaved records and native JSON imports. A code/UI revision
    # must not reload the server's older starting case over that live dossier.
    source_match=re.search(r'/\*CONFIG_START\*/(.*?)/\*CONFIG_END\*/',st.session_state.manual_html,re.S)
    source_data=json.loads(source_match.group(1)) if source_match else {}
    document_key=hashlib.sha256(json.dumps(source_data,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()
    request=physical_operator(html=html if send_document else None,document_key=document_key,
                              configuration=configuration,response=st.session_state.get('elastic_operator_response'),key='physical_operator')
    if isinstance(request,dict) and request.get('kind')=='document_needed' and request.get('token')!=st.session_state.get('physical_document_token'):
        st.session_state.physical_document_token=request['token']
        st.session_state.physical_force_document=True
        rerun_physical_operator()
    if isinstance(request,dict) and (configuration['active'] or request.get('input',{}).get('purpose') in ('scan_band_geometry','enable_elastic_v1')) and request.get('request_id') and request['request_id']!=st.session_state.get('elastic_operator_processed'):
        if request.get('input',{}).get('purpose')=='enable_elastic_v1':
            try:
                frozen=json.loads(request['fingerprint'])
                if frozen.get('input')!=request['input'] or frozen.get('configuration')!=configuration:
                    raise ValueError('V1 activation/configuration mismatch')
                st.session_state.enable_elastic_v1_pending=True
                response=dict(request_id=request['request_id'],fingerprint=request['fingerprint'],v1_enabled=True)
            except Exception as error:
                response=dict(request_id=request['request_id'],fingerprint=request.get('fingerprint'),error=str(error))
            st.session_state.elastic_operator_processed=request['request_id']
            st.session_state.elastic_operator_response=response
            st.rerun(scope='app')
            return
        if request.get('input',{}).get('purpose')=='elastic_v1':
            try:
                frozen=json.loads(request['fingerprint'])
                if frozen.get('input')!=request['input'] or frozen.get('configuration')!=configuration:
                    raise ValueError('V1 request/configuration mismatch')
                if not configuration.get('v1_elastic'):raise ValueError('Elastic V1 mode required')
                from v1_physics.engine import calculate as calculate_v1,revision as v1_revision,SOURCE_REVISION_AT_IMPORT as v1_import_revision
                if v1_revision()!=v1_import_revision:raise RuntimeError('Code V1 modifié : redémarrer le serveur / V1 code changed: restart server')
                # Independent result cache; never reuses or overwrites flaw RF.
                cache=st.session_state.setdefault('elastic_v1_result_cache',{})
                cache_key=(request['fingerprint'],v1_revision())
                if cache_key in cache:
                    v1_rf=json.loads(json.dumps(cache[cache_key]));v1_rf['reused_calculation']=True
                else:
                    bar=st.progress(0,text='V1 : RF élastique / Elastic RF')
                    def v1_progress(done,total,label):bar.progress(min(done/total,1.),text=label+' · '+str(done)+'/'+str(total))
                    from threadpoolctl import threadpool_limits
                    with threadpool_limits(limits=1):v1_rf=calculate_v1(request['input'],configuration,v1_progress)
                    cache[cache_key]=v1_rf
                    while len(cache)>4:del cache[next(iter(cache))]
                    bar.empty()
                response=dict(request_id=request['request_id'],fingerprint=request['fingerprint'],v1_rf=v1_rf)
            except Exception as error:
                if 'bar' in locals():bar.empty()
                response=dict(request_id=request['request_id'],fingerprint=request.get('fingerprint'),error=str(error))
            st.session_state.elastic_operator_processed=request['request_id']
            st.session_state.elastic_operator_response=response
            rerun_physical_operator()
            return
        if request.get('input',{}).get('purpose')=='scan_band_geometry':
            try:
                if json.loads(request['fingerprint']).get('input')!=request['input']:raise ValueError('Planning fingerprint mismatch')
                import importlib,scan_band_geometry,coverage_geometry
                importlib.reload(scan_band_geometry)
                importlib.reload(coverage_geometry)
                build_scan_bands=scan_band_geometry.build
                audit_target_volume=coverage_geometry.audit
                case=request['input']['case']
                plan=build_scan_bands(case,access_surface=request['input'].get('access_surface','MAIN'))
                plan['target_audit']=audit_target_volume(case)
                plan['source_case']=case
                plan['planner_revision']=hashlib.sha256(b''.join((ROOT/name).read_bytes() for name in ('scan_band_geometry.py','coverage_geometry.py','tube_access.py','nozzle_domain.py'))).hexdigest()
                plan['source_fingerprint']=hashlib.sha256(request['fingerprint'].encode()).hexdigest()
                response=dict(request_id=request['request_id'],fingerprint=request['fingerprint'],scan_band_plan=plan)
            except Exception as error:
                response=dict(request_id=request['request_id'],fingerprint=request.get('fingerprint'),error=str(error))
            st.session_state.elastic_operator_processed=request['request_id']
            st.session_state.elastic_operator_response=response
            rerun_physical_operator()
            return
        try:
            if getattr(acoustic_engine,'SOURCE_REVISION_AT_IMPORT',None)!=configuration['engine_revision']:
                raise RuntimeError('Le code du moteur a changé : redémarrer le serveur de l’application avant de recalculer. / Engine code changed: restart the application server before recalculating.')
            progress_bar=st.progress(0,text='Calcul du RF 3D / Computing 3D RF')
            def physical_progress(done,total,text):progress_bar.progress(min(done/total,1.),text=text+' · '+str(done)+'/'+str(total))
            result_cache=st.session_state.setdefault('elastic_operator_result_cache',{})
            if request.get('fingerprint') in result_cache:
                rf=json.loads(json.dumps(result_cache[request['fingerprint']]))
                rf['reused_calculation']=True
                rf['original_calculation_seconds']=rf['evaluation_seconds']
                rf['evaluation_seconds']=0.
                response=dict(request_id=request['request_id'],fingerprint=request['fingerprint'],rf=rf)
            else:
                response=acoustic_engine.calculate(request,configuration,physical_progress)
                result_cache[request['fingerprint']]=response['rf']
                while len(result_cache)>4:del result_cache[next(iter(result_cache))]
            progress_bar.empty()
        except Exception as error:
            response=dict(request_id=request['request_id'],fingerprint=request.get('fingerprint'),error=str(error))
        st.session_state.elastic_operator_processed=request['request_id']
        st.session_state.elastic_operator_response=response
        rerun_physical_operator()

render_physical_operator(operator_front(st.session_state.manual_html,manual_text,(ROOT/'assets'/'FICHES_ACOUSTIQUE_FR_EN.html').read_text()),elastic_configuration)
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
