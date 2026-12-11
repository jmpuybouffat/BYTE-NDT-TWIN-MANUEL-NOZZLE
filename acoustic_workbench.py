"""Independent research workbench. Does not replace operator scan signals."""
import json
import streamlit as st
from acoustics.broadband_surface import response

@st.fragment
def render():
    st.markdown('**Calcul RF direct sur une surface finie / Direct finite-surface RF calculation**')
    st.info('Module de recherche indépendant du palpage : milieu scalaire homogène et ouverture effective dans le solide. Sans sabot, réflexions de paroi ni diffusion élastique L/T. / Independent research module: homogeneous scalar solid and effective aperture. No wedge, wall reflections or elastic L/T flaw scattering.')
    with st.form('broadband_research'):
        a,b,c=st.columns(3)
        depth=a.number_input('Profondeur / Depth (mm)',min_value=5.,max_value=22.,value=20.,step=1.)
        lateral=b.number_input('Distance axiale / Axial distance (mm)',min_value=0.,max_value=22.,value=20.,step=1.)
        tilt=c.number_input('Inclinaison normale / Normal tilt (°)',min_value=0.,max_value=90.,value=45.,step=1.)
        length=a.number_input('Longueur / Length (mm)',min_value=1.,max_value=10.,value=6.)
        width=b.number_input('Largeur / Width (mm)',min_value=1.,max_value=6.,value=3.)
        frequency=c.number_input('Fréquence / Frequency (MHz)',min_value=1.,max_value=5.,value=4.)
        calculate=st.form_submit_button('Calculer le signal RF / Compute RF signal')
    if calculate:
        with st.spinner('Intégration fréquentielle / Frequency integration'):
            st.session_state.acoustic_research_result=response(depth_mm=depth,lateral_mm=lateral,tilt_deg=tilt,
                length_mm=length,width_mm=width,frequency_mhz=frequency,aperture_count=16,surface_count=24)
    result=st.session_state.get('acoustic_research_result')
    if result:
        import pandas as pd
        st.line_chart(pd.DataFrame({'Temps / Time (µs)':result['time_us'],'RF (unités relatives / relative units)':result['rf']}).set_index('Temps / Time (µs)'))
        st.write(f"Temps géométrique central / Geometric centre time: {result['center_time_us']:.4f} µs · Pic RF / RF peak: {result['peak_time_us']:.4f} µs")
        st.caption('Réponse large bande issue de l’intégration complexe de la surface et de l’ouverture, puis transformée de Fourier. Amplitude non étalonnée. Paramètres propres à ce module ; aucun lien automatique avec le dossier opérateur. / Broadband complex surface/aperture integration followed by Fourier synthesis. Uncalibrated amplitude. Independent parameters; no automatic link to the operator dossier.')
        st.download_button('Exporter calcul / Export calculation JSON',json.dumps(result,indent=2),file_name='BROADBAND_SURFACE_RESEARCH.json',mime='application/json',on_click='ignore')
