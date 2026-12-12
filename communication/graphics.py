"""Original technical schematics plus plots of the synthetic recorded RF."""
from pathlib import Path
import json,math,os,textwrap
os.environ['MPLCONFIGDIR']='/workspace/work/mpl-demo'
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image,ImageDraw,ImageFont
import sys
LANG=sys.argv[1] if len(sys.argv)>1 else 'FR'
OUT=Path('/workspace/exports/BYTE_NDT_TWIN_PACKAGE_FR_EN_2026-12-12')/LANG;ART=OUT/'visuels'
NAVY='#0b2936';TEAL='#087f82';ORANGE='#e9a23b';INK='#18343f';MUTED='#58717b';BG='#edf4f5'
from translations import EN
def tr(s):return EN.get(s,s) if LANG=='EN' else s
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(n,bold=False):return ImageFont.truetype(BOLD if bold else FONT,n)
def canvas():
 im=Image.new('RGB',(1600,900),BG);return im,ImageDraw.Draw(im)
def text(d,xy,s,size=35,color=INK,bold=False,width=40):
 s=tr(s)
 y=xy[1]
 for line in s.split('\n'):
  for wrapped in textwrap.wrap(line,width=width) or ['']:
   d.text((xy[0],y),wrapped,font=font(size,bold),fill=color);y+=int(size*1.35)
 return y

def box(d,xy,title,body,color=TEAL):
 x,y,w,h=xy;d.rounded_rectangle((x,y,x+w,y+h),radius=22,fill='white',outline='#c8dfe0',width=2)
 d.rectangle((x,y,x+8,y+h),fill=color)
 text(d,(x+30,y+22),title,35,color,True,width=max(12,int(w/21)))
 text(d,(x+30,y+92),body,28,INK,width=max(12,int(w/16)))
def arrow(d,start,end,color=TEAL,width=8):
 d.line((start,end),fill=color,width=width);a=math.atan2(end[1]-start[1],end[0]-start[0]);l=26
 d.polygon([end,(end[0]-l*math.cos(a-.5),end[1]-l*math.sin(a-.5)),(end[0]-l*math.cos(a+.5),end[1]-l*math.sin(a+.5))],fill=color)
def save(im,name):im.save(ART/(name+'.png'))

def build():
 ART.mkdir(exist_ok=True)
 data=json.loads((OUT/'CAS_DEMO_6_POINTS.json').read_text());samples=data['manual_scan']['samples']
 plt.rcParams.update({'font.size':18,'axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':INK,'text.color':INK,'axes.edgecolor':'#9ab6be','xtick.color':MUTED,'ytick.color':MUTED,'font.family':'DejaVu Sans'})
 s=samples[3];w=s['echo_events'][0]['waveform'];t=w['start_us']+np.arange(len(w['rf']))*w['step_us'];gain=100*10**(s['gain_db']/20)
 fig,ax=plt.subplots(figsize=(16,8),facecolor=BG);ax.set_facecolor(BG);ax.plot(t,np.array(w['rf'])*gain,color='#168fc1',lw=2,label=tr('RF signé'));ax.plot(t,np.array(w['envelope'])*gain,color=ORANGE,lw=3,label=tr('Enveloppe'))
 ax.axhline(0,color='#9ab6be',lw=.8);ax.set_xlabel(tr('Temps (µs)'));ax.set_ylabel(tr('Amplitude relative au modèle (%)'));ax.set_title(tr('Une pose · un signal · deux représentations'),loc='left',fontweight='bold',pad=25);ax.legend(loc='upper right',frameon=False)
 ax.text(.01,.03,tr('Cas synthétique · Az −50° · Z −100 mm · orientation 0° · gain 3 dB\nRF direct scalaire enregistré — aucune mesure sur appareil'),transform=ax.transAxes,fontsize=15);ax.grid(alpha=.15);fig.tight_layout(pad=2);fig.savefig(ART/'rf_clean.png',dpi=120);plt.close(fig)
 fig,axes=plt.subplots(3,2,figsize=(16,9),facecolor=BG,sharex=True,sharey=True)
 for i,(ax,s) in enumerate(zip(axes.ravel(),samples)):
  w=s['echo_events'][0]['waveform'];t=w['start_us']+np.arange(len(w['rf']))*w['step_us'];g=100*10**(s['gain_db']/20)
  ax.set_facecolor(BG);ax.plot(t,np.array(w['rf'])*g,color='#168fc1',lw=1.5);ax.plot(t,np.array(w['envelope'])*g,color=ORANGE,lw=2);ax.set_title(f"Point {i+1} · Z {s['z_mm']} mm",loc='left',fontsize=18);ax.set_xlim(3,14);ax.set_ylim(-11,11);ax.grid(alpha=.15)
  if i>=4:ax.set_xlabel(tr('Temps (µs)'))
  if i%2==0:ax.set_ylabel(tr('Amplitude (%)'))
 fig.suptitle(tr('Six captures archivées · même échelle · RF direct scalaire'),x=.05,ha='left',fontweight='bold',fontsize=23);fig.tight_layout(rect=(0,0,1,.95));fig.savefig(ART/'captures_clean.png',dpi=120);plt.close(fig)
 # Concept diagrams are deliberately labelled, distinct from computed plots.
 im,d=canvas();d.rounded_rectangle((140,110,570,800),radius=80,fill='#c9dce1',outline=MUTED,width=5);d.ellipse((140,80,570,220),fill='#e8f1f3',outline=MUTED,width=5)
 d.polygon([(530,350),(620,520),(1230,220),(1150,80)],fill='#efcb92',outline=ORANGE,width=5)
 d.line((200,610,530,610),fill=ORANGE,width=8);d.line((335,625,395,565),fill=ORANGE,width=13)
 d.rounded_rectangle((220,245,325,300),radius=6,fill=ORANGE);d.line((325,270,375,580),fill=MUTED,width=2)
 text(d,(660,400),'Tube Ø400 · e20 mm\nPiquage Ø160 · e12 mm\nAngle des axes : 63°',37,width=31)
 text(d,(660,620),'MF1 : 6 × 3 mm\nProfondeur : 10 mm',40,TEAL,True,width=30)
 text(d,(60,835),'Schéma de principe — proportions et intersection non contractuelles',22,MUTED,width=100);save(im,'geometry')
 im,d=canvas();names=['1 · Nozzle','2 · Préparer','3 · Indications','4 · Sonde / V1','5 · CAD / TCG','6 · Transfert','7 · Palpage','8 · Rapport']
 for i,name in enumerate(names):
  col=i%4;row=i//4;x=55+col*390;y=150+row*340
  box(d,(x,y,350,230),name,['Définir le cas','Documenter l’examen','Construire les variantes','Vérifier le profil','Capturer les références','Justifier la correction','Observer et enregistrer','Relire et expliquer'][i],ORANGE if i==6 else TEAL)
 text(d,(55,70),'De la préparation à la preuve conservée',45,INK,True,width=55);save(im,'workflow')
 im,d=canvas()
 for i,(title,detail) in enumerate([('1 · Azimut','Direction de la normale'),('2 · Inclinaison','Écart à la direction radiale'),('3 · Rotation','Orientation du plan autour de la normale')]):
  x=40+i*520;box(d,(x,100,490,700),title,detail)
  d.polygon([(x+110,580),(x+270,480),(x+390,570),(x+230,680)],fill='#d0e4e6',outline=TEAL,width=4)
  arrow(d,(x+245,570),(x+300,330),ORANGE,10)
  d.arc((x+180,430,x+350,600),start=205,end=495,fill=TEAL,width=7)
 text(d,(60,825),'Convention cylindrique — ne pas assimiler à trois axes cartésiens fixes',24,MUTED,width=95);save(im,'angles')
 im,d=canvas();d.line((500,530,1120,530),fill=ORANGE,width=24);d.rounded_rectangle((720,160,860,210),radius=8,fill=ORANGE);arrow(d,(775,210),(775,515));arrow(d,(810,515),(810,215));arrow(d,(860,210),(1120,530),color='#168fc1');d.arc((1040,450,1200,610),190,495,fill='#168fc1',width=8);arrow(d,(1170,565),(1440,720),color='#168fc1')
 text(d,(70,40),'Fissure ouverte : transmission directe négligeable',40,INK,True,width=65)
 text(d,(70,650),'Réflexion vers la sonde',36,TEAL,True,width=32);text(d,(1140,620),'Diffraction\nautour du bord',34,'#168fc1',True,width=22)
 text(d,(60,825),'Schéma de principe — détectabilité selon configuration et rapport signal/bruit',23,MUTED,width=110);save(im,'opaque')
 im,d=canvas();box(d,(45,150,480,570),'Kirchhoff','Surface finie\nRéponse approchée\nPhases conservées',TEAL);box(d,(560,150,480,570),'GTD','Bords et pointes\nTransitions et ombres\nRecouvrement à retirer',ORANGE);box(d,(1075,150,480,570),'Born','Faible contraste\nAutre famille\nExclu pour la fissure opaque','#168fc1')
 text(d,(55,50),'Choisir selon la physique, pas additionner trois étiquettes',37,INK,True,width=75);text(d,(55,810),'Référence GTD actuelle : SH 2D ; correction P/SV de fissure finie encore à raccorder',24,MUTED,width=100);save(im,'models')
 im,d=canvas();box(d,(50,120,720,260),'Onde T · 4 MHz','VT = 3240 m/s → λT = 0,81 mm');box(d,(830,120,720,260),'Onde L · 4 MHz','VL = 5920 m/s → λL = 1,48 mm',ORANGE)
 text(d,(65,450),'λ = c / f',72,TEAL,True,width=25);text(d,(65,580),'Comparer dimensions et longueur d’onde,\npuis vérifier contraste, angles et bande.',42,INK,width=60)
 text(d,(65,815),'Valeurs de matériau déclarées pour les références, non certifiées pour une pièce réelle',23,MUTED,width=115);save(im,'wavelength')
 im,d=canvas();box(d,(45,90,730,650),'Démontré dans le parcours','Palpage · RF direct scalaire\nVariantes à pose fixe\nSix captures et relecture\nJSON et rapport',TEAL);box(d,(825,90,730,650),'À terminer / vérifier','Sonde et réponse élastiques\nBords GTD couplés L/T\nÉtalonnage compatible\nRV sur matériel',ORANGE);text(d,(50,815),'Les références de recherche ne remplacent pas le raccordement au signal opérateur.',24,MUTED,width=110);save(im,'scope')
 im,d=canvas()
 for i,(t,b) in enumerate([('Votre thème','Pièce · technique · public'),('Un cas pilote','Objectifs · scénario · variantes'),('Un support durable','Exercices · captures · bilan')]):box(d,(45+i*520,200,480,450),t,b,TEAL if i!=1 else ORANGE)
 text(d,(55,80),'Créer des twins adaptés aux thèmes des formateurs',43,INK,True,width=65);save(im,'service')
 im,d=canvas();box(d,(60,230,610,380),'Pose RV','Position · orientation\nContact et repère',ORANGE);box(d,(930,230,610,380),'Twin manuel','Calcul · signal\nEnregistrement · retour',TEAL);arrow(d,(680,350),(915,350));arrow(d,(915,490),(680,490));text(d,(100,60),'Recaler le geste et vérifier la latence avec Fabien',40,INK,True,width=65);text(d,(80,740),'API documentée · mm · axe tube Z · tests matériels et transport RV à réaliser',27,MUTED,width=100);save(im,'vr')
 im,d=canvas();box(d,(60,160,700,560),'Démo · 10 minutes','Cas → geste → signal\nUne variante\nRelecture et rapport');box(d,(840,160,700,560),'Atelier · 90 minutes','Préparer et pratiquer\nComparer un paramètre\nJustifier une capture',ORANGE);save(im,'workshop')
 # Hero uses the actual RF plot and actual monitor capture in the slide/video.
 im=Image.open(ART/'rf_clean.png').convert('RGB');im.resize((1600,900)).save(ART/'hero.png')
 print('Generated original technical diagrams and recorded-RF plots',flush=True)
if __name__=='__main__':build()
