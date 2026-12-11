"""Generate bilingual visual teaching sheets and editable presentation."""
from pathlib import Path
import html, math
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
ROOT=Path(__file__).resolve().parents[1]
CARDS=[
('Dérivées','Derivatives','Une petite variation, un effet mesurable.','A small change, a measurable effect.','Déplacer la sonde de Δz ; observer ΔA.','Move the probe by Δz; observe ΔA.','dA/dz ≈ [A(z+h) − A(z−h)] / (2h)','Quelle unité pour dA/dz ? Amplitude relative par mm.','What unit for dA/dz? Relative amplitude per mm.'),
('Dérivées partielles','Partial derivatives','Un champ dépend de plusieurs coordonnées.','A field depends on several coordinates.','Faire varier z en conservant la profondeur et le temps.','Vary z while holding depth and time fixed.','u = u(x,z,t) ; ∂u/∂z','Ne pas confondre déplacement de la sonde et oscillation de la matière.','Distinguish probe motion from particle oscillation.'),
('Équation des ondes','Wave equation','Une perturbation se propage à vitesse finie.','A disturbance propagates at finite speed.','En milieu homogène, le temps dépend du trajet.','In a homogeneous medium, travel time depends on path.','∂²u/∂t² = c² ∇²u ; τ = L/c','Cette équation scalaire ne décrit pas toutes les conversions élastiques L/T.','This scalar equation does not describe all elastic L/T conversions.'),
('Intégrales de surface','Surface integrals','Chaque petite surface contribue au signal.','Every small surface contributes to the signal.','Additionner les contributions complexes de la sonde et de l’indication.','Sum complex contributions from the probe and reflector.','H(f) ≈ Σⱼ Kⱼ(f) ΔSⱼ','Le maillage doit être assez fin pour conserver les phases.','The mesh must be fine enough to preserve phase.'),
('Nombres complexes','Complex numbers','Deux ondes peuvent se renforcer ou s’annuler.','Two waves can reinforce or cancel.','Même amplitude : changer la phase change la somme.','Same amplitude: changing phase changes the sum.','A exp(iφ) ; A + A exp(iπ) = 0','Une amplitude nulle peut résulter d’une interférence.','Zero amplitude can result from interference.'),
('Transformée de Fourier','Fourier transform','Des fréquences combinées forment une impulsion.','Combined frequencies form a pulse.','Conserver amplitude et phase pour reconstruire le signal RF.','Keep amplitude and phase to reconstruct the RF signal.','s(t) = Re ∫ H(f) S(f) exp(−i2πft) df','RF oscillant et enveloppe sont deux représentations différentes.','Oscillating RF and envelope are different representations.'),
('Convergence numérique','Numerical convergence','Affiner le maillage, puis comparer.','Refine the mesh, then compare.','Comparer deux calculs avec les mêmes paramètres physiques.','Compare calculations with identical physical parameters.','ε = ‖s_fin − s_grossier‖ / ‖s_fin‖','Convergence numérique ≠ validation expérimentale.','Numerical convergence ≠ experimental validation.'),
]

def diagram(i):
    start='<svg viewBox="0 0 640 200" role="img" aria-label="Schéma pédagogique / Teaching diagram"><rect width="640" height="200" fill="#eff6fa"/>'
    if i in (0,1,2,3):
        content='<path d="M40 40 H600 M40 165 H600" stroke="#627d8c" stroke-width="3"/><rect x="80" y="20" width="55" height="20" fill="#e49a30"/><path d="M110 40 L310 145 L500 40" fill="none" stroke="#087c78" stroke-width="4"/><path d="M285 155 L340 125" stroke="#e49a30" stroke-width="8"/><text x="85" y="190" font-size="17">sonde / probe → indication → retour / return</text>'
        if i==3: content+='<g fill="#d3505a">'+''.join(f'<circle cx="{290+k*9}" cy="{151-k*5}" r="3"/>' for k in range(6))+'</g>'
    else:
        pts=' '.join(f'{x},{100-45*math.sin(x/22)* (math.exp(-((x-320)/120)**2) if i==5 else 1)}' for x in range(30,610,3))
        content=f'<path d="M25 100 H615" stroke="#a4b6c0"/><polyline points="{pts}" fill="none" stroke="#087c78" stroke-width="3"/><text x="35" y="185" font-size="17">{["phase / interférences","fréquences → signal RF","maillage → comparaison"][i-4]}</text>'
    return start+content+'</svg>'

style='''body{font:18px system-ui;color:#193145;margin:0;background:#f4f7fa}nav{position:sticky;top:0;background:white;padding:12px;border-bottom:2px solid #087c78;z-index:2}a{margin-right:15px}main{max-width:1000px;margin:auto;padding:16px}.card{background:white;border:1px solid #c5d4dd;border-radius:10px;padding:22px;margin:20px 0;break-inside:avoid}h2{font-size:27px;margin:0 0 12px}.message{font-size:24px;font-weight:650}svg{width:100%;margin:12px 0}.equation{background:#edf5f8;padding:12px;font-family:monospace;overflow-wrap:anywhere}summary{cursor:pointer}small{color:#536b78}@media print{nav,button{display:none}.card{break-after:page;border:0;margin:0}body{background:white}.card details{display:block}}'''
parts=['<!doctype html><html lang="fr"><meta charset="utf-8"><title>BYTE NDT — Fiches acoustique / Acoustic cards</title><style>'+style+'</style><body><nav><a href="#FR">Français</a><a href="#EN">English</a><button onclick="print()">Imprimer / PDF</button></nav><main>']
for lang,offset in [('FR',0),('EN',1)]:
    parts.append(f'<h1 id="{lang}">'+('Comprendre le calcul acoustique' if lang=='FR' else 'Understanding acoustic computation')+'</h1>')
    parts.append('<p>'+('Schémas de principe : ils ne représentent pas un résultat calculé du nozzle. Le panneau RF direct est scalaire ; la chaîne élastique complète reste à intégrer.' if lang=='FR' else 'Concept diagrams, not computed nozzle results. The direct RF panel is scalar; the complete elastic chain remains to be integrated.')+'</p>')
    for i,c in enumerate(CARDS):
        title,message,example,equation,exercise=c[offset],c[2+offset],c[4+offset],c[6],c[7+offset]
        parts.append(f'<article class="card"><h2>{i+1} · {html.escape(title)}</h2><p class="message">{html.escape(message)}</p>'+diagram(i)+f'<p>{html.escape(example)}</p><details><summary>'+('Approfondir — prépa / étudiant' if lang=='FR' else 'Further study — student')+f'</summary><p class="equation">{html.escape(equation)}</p><p>{html.escape(exercise)}</p></details></article>')
parts.append('</main></body></html>')
(ROOT/'assets/FICHES_ACOUSTIQUE_FR_EN.html').write_text(''.join(parts))
prs=Presentation();prs.slide_width=Inches(13.333);prs.slide_height=Inches(7.5)
def textbox(slide,x,y,w,h,text,size,bold=False):
    box=slide.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h))
    p=box.text_frame.paragraphs[0];p.text=text;p.font.size=Pt(size);p.font.bold=bold;p.font.color.rgb=RGBColor.from_string('193145')
for lang,offset in [('FR',0),('EN',1)]:
    for i,c in enumerate(CARDS):
        slide=prs.slides.add_slide(prs.slide_layouts[6])
        textbox(slide,.6,.35,12,1,f'BYTE NDT · {lang} · {i+1} — {c[offset]}',30,True)
        textbox(slide,.6,1.35,12,1,c[2+offset],27,True)
        # Editable concept drawing, deliberately not a simulation result.
        from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
        for x,y,w,h,color in ([(1,2.7,.8,.25,'E49A30'),(4.5,4.2,1.1,.15,'E49A30')] if i<4 else []):
            sh=slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x),Inches(y),Inches(w),Inches(h));sh.fill.solid();sh.fill.fore_color.rgb=RGBColor.from_string(color);sh.line.fill.background()
        for x1,y1,x2,y2 in ([(1.4,2.95,5,4.2),(5,4.2,8.5,2.95)] if i<4 else []):
            line=slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1),Inches(y1),Inches(x2),Inches(y2));line.line.color.rgb=RGBColor.from_string('087C78');line.line.width=Pt(3)
        if i>=4:
            points=[(1+j*.075,3.5-.55*math.sin(j/3)*(math.exp(-((j-48)/20)**2) if i==5 else 1)) for j in range(100)]
            for (x1,y1),(x2,y2) in zip(points,points[1:]):
                wave=slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,Inches(x1),Inches(y1),Inches(x2),Inches(y2));wave.line.color.rgb=RGBColor.from_string('087C78');wave.line.width=Pt(2)
        textbox(slide,9,2.8,3.7,1.8,c[4+offset],20)
        textbox(slide,.6,4.8,12,.8,c[6],22)
        textbox(slide,.6,5.75,12,.9,c[7+offset],20)
        textbox(slide,.6,7,12,.3,'Schéma de principe / Concept diagram · Modèle complet en cours / Full model in progress',11)
prs.save(ROOT/'assets/FICHES_ACOUSTIQUE_FR_EN.pptx')
print('Generated 14 bilingual cards and 14 editable slides')
