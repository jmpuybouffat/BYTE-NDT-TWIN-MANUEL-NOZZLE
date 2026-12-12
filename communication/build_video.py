"""Captioned bilingual videos using actual browser footage and operator images."""
from pathlib import Path
import json,subprocess,textwrap,shutil,concurrent.futures,sys
from PIL import Image,ImageDraw,ImageFont
from content import SLIDES
BASE=Path('/workspace/exports/BYTE_NDT_TWIN_PACKAGE_FR_EN_2026-12-12');FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
SCENES=[(0,7),(5,15),(6,13),(7,13),(8,13),(4,12),(3,10),(14,12),(15,11),(13,15),(16,11),(17,10)]
def call(args):subprocess.run(args,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
def font(size,bold=False):return ImageFont.truetype(BOLD if bold else FONT,size)
def write(d,xy,string,size,color,width,bold=False):
 y=xy[1]
 for line in textwrap.wrap(string,width=width):d.text((xy[0],y),line,font=font(size,bold),fill=color);y+=int(size*1.35)
 return y

def timestamp(t):
 ms=round(t*1000);h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000);return f'{h:02}:{m:02}:{s:02},{ms:03}'

def encode(item):
 image,duration,output=item
 call(['ffmpeg','-hide_banner','-loglevel','error','-y','-loop','1','-framerate','25','-i',str(image),'-t',str(duration),'-c:v','libx264','-preset','veryfast','-crf','22','-pix_fmt','yuv420p','-r','25','-threads','2','-an',str(output)])

def build(lang):
 out=BASE/lang;work=out/'sources_video'/'edit';work.mkdir(exist_ok=True)
 key=lang.lower();jobs=[];clips=[];subtitles={'FR':[],'EN':[]};script=[];clock=0
 for n,(index,duration) in enumerate(SCENES):
  item=SLIDES[index];clip=work/f'{n:02}.mp4';clips.append(clip)
  for sublang in ['FR','EN']:
   text=' '.join(item[sublang.lower()+'_points'])
   subtitles[sublang]+=[f'{n+1}\n{timestamp(clock)} --> {timestamp(clock+duration)}\n{text}\n']
  script.append({'chapter':n+1,'start_s':clock,'duration_s':duration,'title':item[key],'caption':' '.join(item[key+'_points']),'image':('10_monitor_video.png' if index==0 else item['image']),'live_capture':index==5})
  if index==5:
   timing=json.loads((out/'sources_video/capture_timing.json').read_text());raw=out/'sources_video'/timing['raw_file']
   caption='VERSION DE PRÉPARATION · RF DIRECT SCALAIRE' if lang=='FR' else 'PREPARATION EDITION · DIRECT SCALAR RF'
   banner=work/'live_banner.txt';banner.write_text(caption)
   filt=f"fps=25,scale=1280:720,setsar=1,tpad=stop_mode=clone:stop_duration=3,drawbox=x=890:y=0:w=390:h=28:color=0x0b2936:t=fill,drawtext=fontfile={FONT}:textfile={banner}:fontsize=12:fontcolor=white:x=900:y=8"
   call(['ffmpeg','-hide_banner','-loglevel','error','-y','-ss',str(timing['start_s']),'-i',str(raw),'-t',str(duration),'-vf',filt,'-c:v','libx264','-preset','veryfast','-crf','22','-pix_fmt','yuv420p','-threads','2','-an',str(clip)])
  else:
   im=Image.new('RGB',(1280,720),'#f3f7f8');d=ImageDraw.Draw(im);d.rectangle((0,0,1280,10),fill='#087f82')
   d.text((32,28),'BYTE NDT · MANUAL NOZZLE TWIN',font=font(16,True),fill='#087f82')
   write(d,(32,66),item[key],37,'#0b2936',58,True)
   imagekey='10_monitor_video.png' if index==0 else item['image'];path=out/'visuels'/(imagekey if imagekey.endswith('.png') else imagekey+'.png')
   pic=Image.open(path).convert('RGB');pic.thumbnail((870,460));im.paste(pic,(30+(870-pic.width)//2,175+(460-pic.height)//2))
   y=185
   for point in item[key+'_points']:
    y=write(d,(940,y),point,23,'#18343f',20)+22
   d.rectangle((0,665,1280,720),fill='#0b2936');footer=('Préparation · captures actuelles : RF direct scalaire · vidéo sans narration' if lang=='FR' else 'Preparation · current captures: direct scalar RF · video without narration')
   d.text((30,683),footer,font=font(16),fill='white');d.text((1190,683),f'{n+1:02}/{len(SCENES)}',font=font(16),fill='#8ce0d4')
   image=work/f'{n:02}.png';im.save(image);jobs.append((image,duration,clip))
  clock+=duration
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(encode,jobs))
 listing=work/'concat.txt';listing.write_text('\n'.join("file '"+str(p)+"'" for p in clips))
 intermediate=work/'assembled.mp4'
 call(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',str(listing),'-c','copy','-movflags','+faststart',str(intermediate)])
 for sublang in ('FR','EN'):(out/f'SUBTITLES_{sublang}.srt').write_text('\n'.join(subtitles[sublang]))
 final=out/f'BYTE_NDT_VIDEO_{lang}.mp4'
 call(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(intermediate),'-i',str(out/'SUBTITLES_FR.srt'),'-i',str(out/'SUBTITLES_EN.srt'),'-map','0:v:0','-map','1:0','-map','2:0','-c:v','copy','-c:s','mov_text','-metadata:s:s:0','language=fra','-metadata:s:s:1','language=eng','-disposition:s:0','0','-disposition:s:1','0','-movflags','+faststart',str(final)])
 (out/f'VIDEO_STORYBOARD_{lang}.json').write_text(json.dumps({'language':lang,'duration_s':clock,'narration':False,'edition':'PREPARATION_DIRECT_SCALAR_RF','chapters':script},indent=2,ensure_ascii=False))
 print('Built captioned video:',lang,clock,'seconds',round(final.stat().st_size/1024/1024,2),'MB',flush=True)
 return final
if __name__=='__main__':
 for lang in ('FR','EN'):build(lang)
