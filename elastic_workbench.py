"""Read-only dossier bridge, separate from the live scalar operator signal."""
import hashlib
import json
import re
import streamlit as st
from acoustics.dossier_crack import calculate, FIELDS, MODEL


def configuration(document):
    match=re.search(r'/\*CONFIG_START\*/(.*?)/\*CONFIG_END\*/',document,re.S)
    if not match:raise ValueError('Configuration du dossier absente / Missing dossier configuration')
    return json.loads(match[1])


@st.fragment
def render(document):
    st.markdown('**Réponse élastique d’une indication du dossier / Elastic response of a dossier indication**')
    st.info('Recherche : fissure ouverte équivalente, force ponctuelle à 0,1 mm sous la surface, déplacement mécanique en mètres pour une excitation de 1 N. Ce calcul ne représente pas encore la sonde MWB, le sabot ou l’étalonnage. Il ne modifie ni les captures ni le signal du poste opérateur. / Research: equivalent open crack, effective point force 0.1 mm below the surface, mechanical displacement in metres for a 1 N excitation. MWB probe, wedge and calibration are not represented. Operator captures and signals remain unchanged.')
    uploaded=st.file_uploader('Dossier à étudier — votre dernier JSON / Dossier to study — your latest JSON',type=['json'],key='elastic_dossier_upload')
    try:
        if uploaded is not None:
            if uploaded.size>32*1024*1024:raise ValueError('JSON > 32 MB')
            data=json.loads(uploaded.getvalue().decode('utf-8-sig'))
            origin=uploaded.name
        else:
            data=configuration(document);origin='Configuration à l’ouverture / Configuration at page load'
        if not isinstance(data,dict):raise ValueError('Dossier JSON requis / Dossier JSON required')
        flaws=[v for v in data.get('indications',[]) if isinstance(v,dict) and v.get('enabled',True) and v.get('diameter_mm') is None and all(isinstance(v.get(k), (int,float)) and not isinstance(v.get(k),bool) for k in FIELDS[:6])]
        if not flaws:
            st.warning('Aucune indication plane complètement positionnée / No fully positioned planar indication');return
        revision=hashlib.sha256(json.dumps(data,sort_keys=True,allow_nan=False).encode()).hexdigest()
    except (ValueError,TypeError,KeyError) as exc:
        st.error(str(exc));return
    st.caption(origin+' · '+revision[:8]+' · Les modifications faites dans le twin nécessitent un nouvel export JSON ici. / Export and load a fresh JSON here after editing the twin.')
    selected=st.selectbox('Indication',range(len(flaws)),format_func=lambda i:str(flaws[i]['id']),key='elastic_flaw')
    flaw=flaws[selected];plan=data['scan_plan'];material=data['material']
    with st.form('elastic_dossier_calculation'):
        a,b,c=st.columns(3)
        az=a.number_input('Azimut sonde / Probe azimuth (°)',value=float(flaw['azimuth_deg']))
        z=b.number_input('Z sonde / Probe Z (mm)',value=float(flaw['z_mm'])-float(flaw['depth_mm']))
        heading=c.number_input('Orientation sonde / Probe heading (°)',value=float(plan.get('beam_heading_deg',0)))
        density=a.number_input('Masse volumique déclarée / Declared density (kg/m³)',min_value=1.,value=float(material.get('density_kg_m3',7850.)))
        vl=b.number_input('Vitesse L déclarée / Declared L speed (m/s)',min_value=1.,value=float(material.get('VL_m_s',5920.)))
        st.caption('7850 kg/m³ et 5920 m/s sont des hypothèses affichées si absentes du dossier ; confirmer pour le matériau étudié. / Defaults are declared assumptions when absent from the dossier; confirm for your material.')
        parameters={'Aucune / None':None,'Longueur / Length':'length_mm','Hauteur dans le plan / In-plane height':'width_mm','Orientation normale / Normal orientation':'orientation_deg','Inclinaison normale / Normal tilt':'normal_tilt_deg','Rotation dans le plan / In-plane roll':'roll_deg'}
        label=c.selectbox('Paramètre à comparer / Comparison parameter',list(parameters))
        # An explicit value avoids silently treating the three rotations as Cartesian axes.
        changed=c.number_input('Valeur variante (mm ou °) / Variant value (mm or °)',value=8.)
        st.caption('Angles : azimut de normale, inclinaison de normale, rotation autour de la normale. Pose et excitation identiques entre référence et variante. / Angles: normal azimuth, normal tilt, roll about the normal. Pose and excitation remain fixed across the comparison.')
        submit=st.form_submit_button('Calculer et comparer / Calculate and compare')
    if submit:
        try:
            with st.spinner('Intégration élastique de la surface / Elastic surface integration'):
                variant=(parameters[label],changed) if parameters[label] else None
                result=calculate(data,flaw['id'],dict(azimuth_deg=az,z_mm=z,heading_deg=heading),density=density,longitudinal_speed=vl,variant=variant)
                st.session_state.elastic_dossier_result=(revision,result)
        except (ValueError,KeyError,TypeError,ArithmeticError) as exc:
            st.error(str(exc))
            st.session_state.pop('elastic_dossier_result',None)
    saved=st.session_state.get('elastic_dossier_result')
    if not saved or saved[0]!=revision or saved[1]['dossier_indication_id']!=flaw['id']:return
    result=saved[1]
    if result.get('model')!=MODEL:
        st.info('Modèle de phase mis à jour : relancer le calcul. / Phase model updated: calculate again.')
        return
    st.warning('Étalonnage non appliqué à ce calcul mécanique : les références V1/CAD du moteur scalaire ne sont pas transférées. / Calibration is not applied to this mechanical calculation: scalar-engine V1/DAC references are not transferred.')
    st.caption('Résultat au clic Calculer, selon les paramètres exportés ci-dessous. / Result from the last Calculate click, with parameters in the export below.')
    import pandas as pd
    waves=result['results'];reference=waves['reference'];time=reference['time_us']
    rf={name:wave['rf_displacement_m'] for name,wave in waves.items()}
    env={name:wave['envelope_displacement_m'] for name,wave in waves.items()}
    domain=reference['model_domain']
    st.markdown('**Hypothèse : fissure ouverte à faces libres, transmission directe négligeable. / Assumption: open traction-free crack, negligible direct transmission.**')
    st.dataframe([dict(mode=mode,**values) for mode,values in domain['waves'].items()],hide_index=True)
    st.caption('Dimensions / longueur d’onde à la fréquence centrale. Vérifier également la bande, les angles et les bords. Born est exclu pour cette hypothèse de fissure opaque. La diffraction GTD canonique SH est vérifiée séparément ; aucune correction GTD P/SV de bord n’est ajoutée à ce signal. / Size/wavelength at centre frequency. Bandwidth, angles and edges also matter. Born is excluded for this opaque-crack model. Canonical SH GTD is verified separately; no P/SV GTD edge correction is added to this signal.')
    st.markdown('**RF signé / Signed RF — m**')
    st.line_chart(pd.DataFrame(rf,index=pd.Index(time,name='µs')))
    st.markdown('**Enveloppe / Envelope — m**')
    st.line_chart(pd.DataFrame(env,index=pd.Index(time,name='µs')))
    st.dataframe([dict(état=name,pic_m=w['peak_displacement_m'],temps_pic_us=w['peak_time_us'],longueur_mm=w['indication']['length_mm'],orientation_deg=w['indication']['orientation_deg'],inclinaison_deg=w['indication']['normal_tilt_deg'],rotation_deg=w['indication']['roll_deg']) for name,w in waves.items()],hide_index=True)
    if result['peak_change_db'] is not None:st.write(f"Variation du pic / Peak change : {result['peak_change_db']:+.3f} dB")
    minimum=min(w['minimum_leg_wavelengths'] for w in waves.values())
    st.caption(f"Trajet minimal / Minimum leg: {minimum:.2f} longueurs d’onde / wavelengths. Pas de normalisation propre à chaque courbe. / No individual curve normalization.")
    if minimum<3:st.warning('Trajet court pour l’approximation radiative : résultat exploratoire. / Short path for the radiative approximation: exploratory result.')
    st.download_button('Exporter RF et paramètres / Export RF and parameters',json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2),file_name='BYTE_NDT_ELASTIC_CRACK_RESEARCH.json',mime='application/json',on_click='ignore')
