"""Render compact animated workflow diagrams with Pillow and NumPy."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import math

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'assets/retro/workflows'
SCALE=2
FONT=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',28)
PLANS={
    'handover': {'color':'#C65A09','tint':'#FFF0DA','labels':['PDF files','Extraction','Human review','Excel export'],'icons':['document','extract','review','table']},
    'legal': {'color':'#7541BA','tint':'#F0E8FF','labels':['Legal documents','Retrieval','AI answer'],'icons':['legal','retrieve','answer']},
    'asr': {'color':'#087F9C','tint':'#DDF6FA','labels':['Speech audio','ASR model','Transcript','Evaluation'],'icons':['audio','chip','document','evaluate']},
}

def rect(draw,box,**kwargs):
    draw.rounded_rectangle(tuple(round(v*SCALE) for v in box),radius=kwargs.pop('radius',0)*SCALE,**kwargs)

def line(draw,points,fill,width=2):
    draw.line([(round(x*SCALE),round(y*SCALE)) for x,y in points],fill=fill,width=width*SCALE,joint='curve')

def ellipse(draw,box,**kwargs):
    draw.ellipse(tuple(round(v*SCALE) for v in box),**kwargs)

def icon(draw,name,cx,cy,color,progress):
    if name in ('document','legal','extract','review','retrieve','evaluate'):
        rect(draw,(cx-14,cy-21,cx+12,cy+17),radius=2,outline=color,width=2*SCALE)
        for j in range(3):
            line(draw,[(cx-8,cy-11+j*8),(cx+6,cy-11+j*8)],color,1)
    if name in ('extract','retrieve','evaluate'):
        ellipse(draw,(cx-1,cy-1,cx+19,cy+19),outline=color,width=2*SCALE)
        line(draw,[(cx+16,cy+16),(cx+24,cy+24)],color,3)
    if name=='review':
        ellipse(draw,(cx+10,cy-22,cx+23,cy-9),outline=color,width=2*SCALE)
        line(draw,[(cx+7,cy+8),(cx+12,cy+13),(cx+24,cy-2)],'#16834A',3)
    if name=='legal':
        line(draw,[(cx,cy-10),(cx,cy+11),(cx-8,cy+11)],color,2)
        line(draw,[(cx-11,cy-5),(cx+11,cy-5)],color,2)
        for x in (cx-9,cx+9):
            line(draw,[(x,cy-5),(x-4,cy+3),(x+4,cy+3),(x,cy-5)],color,1)
    if name=='table':
        rect(draw,(cx-21,cy-19,cx+21,cy+19),radius=3,outline=color,width=2*SCALE)
        rect(draw,(cx-19,cy-17,cx+19,cy-8),radius=0,fill=color)
        for x in (-7,7):line(draw,[(cx+x,cy-7),(cx+x,cy+18)],color,1)
        for y in (1,10):line(draw,[(cx-20,cy+y),(cx+20,cy+y)],color,1)
    if name=='answer':
        rect(draw,(cx-23,cy-19,cx+23,cy+13),radius=7,outline=color,width=2*SCALE)
        line(draw,[(cx-14,cy+13),(cx-14,cy+23),(cx-3,cy+13)],color,2)
        for y in (-9,0):line(draw,[(cx-14,cy+y),(cx+14,cy+y)],color,2)
    if name=='chip':
        rect(draw,(cx-17,cy-17,cx+17,cy+17),radius=4,outline=color,width=2*SCALE)
        for p in (-10,0,10):
            line(draw,[(cx+p,cy-23),(cx+p,cy-17)],color)
            line(draw,[(cx+p,cy+17),(cx+p,cy+23)],color)
            line(draw,[(cx-23,cy+p),(cx-17,cy+p)],color)
            line(draw,[(cx+17,cy+p),(cx+23,cy+p)],color)
        for j in range(5):
            amplitude=3+8*(.5+.5*math.sin(progress*math.pi*8+j))
            line(draw,[(cx-10+j*5,cy-amplitude),(cx-10+j*5,cy+amplitude)],color,2)
    if name=='audio':
        rect(draw,(cx-6,cy-24,cx+6,cy-2),radius=6,outline=color,width=2*SCALE)
        line(draw,[(cx-11,cy-9),(cx-11,cy+3),(cx,cy+9),(cx+11,cy+3),(cx+11,cy-9)],color)
        line(draw,[(cx,cy+9),(cx,cy+17)],color)
        for j in range(9):
            x=cx-24+j*6
            amplitude=2+4*(.5+.5*math.sin(progress*math.pi*12+j*.8))
            line(draw,[(x,cy+25-amplitude),(x,cy+25+amplitude)],color,1)

def render(name,plan):
    count=len(plan['labels'])
    centers=[72,216,360,504] if count==4 else [96,288,480]
    box_width=108 if count==4 else 132
    color=plan['color']
    frames=[]
    for k in range(96):
        t=k/96
        active=min(int(t*count),count-1)
        image=Image.new('RGB',(576*SCALE,192*SCALE),'#F8FAFD')
        draw=ImageDraw.Draw(image)
        rect(draw,(1,1,575,191),radius=10,outline='#D5DFEB',width=SCALE)
        for i,cx in enumerate(centers):
            left,right=cx-box_width/2,cx+box_width/2
            rect(draw,(left,29,right,165),radius=9,fill=plan['tint'] if i==active else '#FFFFFF',outline=color if i==active else '#D4DDEA',width=(3 if i==active else 1)*SCALE)
            icon(draw,plan['icons'][i],cx,77,color,t)
            words=plan['labels'][i].split()
            lines=[' '.join(words)] if len(plan['labels'][i])<13 else words
            for j,label in enumerate(lines):
                draw.text((cx*SCALE,(126+j*17)*SCALE),label,font=FONT,anchor='mm',fill='#17243A')
            if i<count-1:
                start=cx+box_width/2+5
                end=centers[i+1]-box_width/2-5
                line(draw,[(start,90),(end,90)],'#9AAABD',2)
                line(draw,[(end-5,85),(end,90),(end-5,95)],'#9AAABD',2)
                # A packet moves across each connector in processing order.
                phase=t*count
                if int(phase)==i:
                    x=start+(end-start)*(phase-i)
                    rect(draw,(x-4,86,x+4,94),radius=2,fill=color)
        if active==count-1:
            x=centers[-1]+box_width/2-13
            ellipse(draw,(x-7,35,x+7,49),fill='#16834A')
            line(draw,[(x-4,42),(x-1,45),(x+4,39)],'#FFFFFF',1)
        frames.append(image.resize((576,192),Image.Resampling.LANCZOS))
    frames[36].save(OUT/f'{name}.png',optimize=True)
    sample=Image.new('RGB',(576,192*3))
    for j,k in enumerate((0,36,78)):sample.paste(frames[k],(0,j*192))
    palette=sample.quantize(colors=255,dither=Image.Dither.NONE)
    indexed=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in frames]
    delta=[indexed[0]]
    previous=np.asarray(indexed[0])
    for im in indexed[1:]:
        current=np.asarray(im)
        changed=current.copy()
        changed[current==previous]=255
        frame=Image.fromarray(changed,mode='P')
        frame.putpalette(palette.getpalette())
        delta.append(frame)
        previous=current
    delta[0].save(OUT/f'{name}.gif',save_all=True,append_images=delta[1:],duration=[80,80,90]*32,loop=0,optimize=False,disposal=1,transparency=255)
    print(name,'576 × 192, 96 frames, eight seconds')

if __name__=='__main__':
    for name,plan in PLANS.items():render(name,plan)
