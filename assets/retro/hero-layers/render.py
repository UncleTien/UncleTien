from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
import math, random

root=Path(__file__).resolve().parents[3]
assets=root/'assets/retro'
layers=assets/'hero-layers'
base=Image.open(assets/'hero.png').convert('RGBA')
W,H=base.size
logo_mask=Image.new('L',(W,H))
md=ImageDraw.Draw(logo_mask)
md.polygon([(233,97),(865,61),(902,73),(870,190),(803,208),(233,247),(173,223),(196,165)],fill=255)
md.polygon([(350,213),(746,197),(719,244),(330,258)],fill=255)
energy_frames=[Image.open(layers/f'energy-{i}.png').convert('RGBA') for i in range(4)]
aura_frames=[]
core=Image.new('L',(144,208))
ImageDraw.Draw(core).ellipse((40,45,104,177),fill=255)
core=core.filter(ImageFilter.GaussianBlur(3))
for i in range(4):
    source=Image.open(layers/f'aura-{i}.png').convert('RGBA').resize((144,208),Image.Resampling.NEAREST)
    # Align the flame envelope by row so its crown and base share the body axis.
    rgba=np.asarray(source)
    offsets=[]
    for row in rgba:
        visible=np.flatnonzero(row[:,3]>90)
        offsets.append(72-(visible[0]+visible[-1])/2 if len(visible) else 0)
    smooth=np.convolve(np.pad(offsets,(6,6),mode='edge'),np.ones(13)/13,mode='valid')
    aligned=np.zeros_like(rgba)
    for y,offset in enumerate(smooth):
        shift=int(round(np.clip(offset,-18,18)))
        if shift>=0:
            aligned[y,shift:]=rgba[y,:source.width-shift]
        else:
            aligned[y,:shift]=rgba[y,-shift:]
    aura_frame=Image.fromarray(aligned)
    alpha=np.asarray(aura_frame.getchannel('A')).astype(float)
    alpha*=1-np.asarray(core)/255
    aura_frame.putalpha(Image.fromarray(alpha.astype('uint8')))
    aura_frames.append(aura_frame)
# Lock the character silhouette while the surrounding keyed flames change.
body_mask=Image.new('L',energy_frames[0].size)
ImageDraw.Draw(body_mask).polygon([(21,4),(43,4),(45,25),(41,29),(43,48),(43,62),(40,86),(45,104),(20,106),(22,88),(24,64),(19,57),(20,35),(24,27)],fill=255)
dragon=Image.open(layers/'shenron.png').convert('RGBA')
# Keep the head and whiskers in front while the long body passes behind the logo.
head_mask=Image.new('L',dragon.size)
ImageDraw.Draw(head_mask).polygon([(440,0),(819,0),(819,154),(712,154),(650,130),(601,83),(440,70)],fill=255)
rng=random.Random(92)
particles=[(rng.uniform(57,105),rng.uniform(58,212),rng.choice([1,2])) for _ in range(12)]
sky=[(rng.randrange(W),rng.randrange(20,H),rng.choice([1,2])) for _ in range(20)]
frames=[]
for k in range(96):
    t=k/96
    angle=t*2*math.pi
    canvas=base.copy()
    # Local energy reflected on rock, without washing out the landscape.
    illumination=Image.new('RGBA',(W,H))
    glow=ImageDraw.Draw(illumination)
    glow.ellipse((20,164,149,232),fill=(74,174,255,int(80+14*math.sin(angle*2))))
    canvas=Image.alpha_composite(canvas,illumination.filter(ImageFilter.GaussianBlur(10)))
    # Periodic column displacement makes the narrow serpent undulate, not the logo.
    arr=np.asarray(dragon)
    warped=np.zeros((dragon.height+112,dragon.width,4),dtype=np.uint8)
    head=np.zeros_like(warped)
    for x in range(dragon.width):
        bend=92*math.sin(math.pi*x/dragon.width)**1.2
        if x > dragon.width*0.7:
            bend*=((dragon.width-x)/(dragon.width*0.3))**2
        dy=round(7+bend+(1+4*(1-x/dragon.width))*math.sin(angle+2*math.pi*x/dragon.width))
        warped[dy:dy+dragon.height,x]=arr[:,x]
        head[dy:dy+dragon.height,x]=arr[:,x]
        head[dy:dy+dragon.height,x,3]=np.minimum(arr[:,x,3],np.asarray(head_mask)[:,x])
    red=(warped[:,:,0]>150)&(warped[:,:,1]<100)&(warped[:,:,2]<100)
    warped[red,0]=np.clip(warped[red,0].astype(float)*(0.9+0.1*math.sin(angle)),0,255).astype('uint8')
    dragon_frame=Image.fromarray(warped)
    canvas.alpha_composite(dragon_frame,(205,12))
    canvas=Image.composite(base,canvas,logo_mask)
    canvas.alpha_composite(Image.fromarray(head),(205,12))
    # Four drawn flame states form a faster outer surge behind the fixed stance.
    aura_phase=(k%16)/4
    aura_key=int(aura_phase)
    aura=Image.blend(aura_frames[aura_key],aura_frames[(aura_key+1)%4],aura_phase-aura_key)
    canvas.alpha_composite(aura,(9,16))
    energy_phase=(k%32)/8
    key=int(energy_phase)
    mix=energy_phase-key
    energy=Image.blend(energy_frames[key],energy_frames[(key+1)%4],mix)
    energy=Image.composite(energy_frames[0],energy,body_mask)
    canvas.alpha_composite(energy,(49,75))
    fx=ImageDraw.Draw(canvas)
    for i,(x,y,speed) in enumerate(particles):
        yy=round(93+(y-93-t*128*speed)%128)
        xx=round(x+2*math.sin(angle+i))//2*2
        if xx<146:
            fx.rectangle((xx,yy,xx+1,yy+1),fill=(190,232,255,255))
    # Small fragments orbit below the levitating character.
    for i in range(3):
        x=round(80+18*math.cos(angle+i*1.2))
        y=round(188+8*math.sin(angle+i*1.2))
        fx.rectangle((x,y,x+3,y+2),fill=(92,100,145,255))
        fx.point((x,y),fill=(181,222,255,255))
    # Sparse ambient gold pixels stay outside the typography.
    for x,y,size in sky:
        yy=round((y-t*H)%H)%H
        if x < 165 or yy < 50 or yy > 275:
            fx.rectangle((x,yy,x+size-1,yy+size-1),fill=(255,224,115,255))
    # Drift tiny pre-existing cloud patches in the upper sky with a periodic offset.
    for box in [(12,21,50,31),(961,17,1007,27)]:
        cloud=base.crop(box)
        dx=round(2*math.sin(angle))
        canvas.alpha_composite(cloud,(box[0]+dx,box[1]))
    # Branches connect Shenron to the logo, with a bright core and broad soft glow.
    arcs=[
        [(891,116),(874,107),(882,93),(859,86),(867,68),(840,72),(830,56),(808,65),(787,61),(772,72),(748,68),(735,79),(714,74)],
        [(714,74),(694,66),(678,79),(653,74),(636,86),(614,80),(597,93),(576,86),(553,97),(531,89),(511,101)],
        [(511,101),(489,92),(469,105),(450,99),(429,110),(409,103),(387,115),(367,109),(346,121)],
        [(855,183),(835,201),(815,194),(795,213),(774,205),(756,221),(731,215),(713,229),(690,222)],
        [(690,222),(669,234),(648,227),(629,240),(607,231),(585,245),(565,237),(543,252)],
        [(228,115),(211,121),(216,138),(198,150),(204,166),(184,178),(193,195),(178,211),(190,225)],
        [(871,88),(890,75),(887,60),(907,47)],
        [(655,75),(649,55),(631,47)],
        [(756,221),(765,238),(753,249)],
    ]
    glow_layer=Image.new('RGBA',(W,H))
    core_layer=Image.new('RGBA',(W,H))
    gd=ImageDraw.Draw(glow_layer)
    cd=ImageDraw.Draw(core_layer)
    for i,points in enumerate(arcs):
        strength=0.28+0.72*(0.5+0.5*math.cos(angle*2-i*0.75))**2
        moving=[(x,y+round(2*math.sin(angle*3+j+i))) if j not in (0,len(points)-1) else (x,y) for j,(x,y) in enumerate(points)]
        gd.line(moving,fill=(42,144,255,round(190*strength)),width=9)
        cd.line(moving,fill=(73,188,255,round(235*strength)),width=4)
        cd.line(moving,fill=(241,250,255,round(255*strength)),width=2)
    canvas=Image.alpha_composite(canvas,glow_layer.filter(ImageFilter.GaussianBlur(3)))
    canvas=Image.alpha_composite(canvas,core_layer)
    frames.append(canvas.convert('RGB'))
frames[0].save(assets/'hero-dragon.png',optimize=True)
# One palette shared by all frames prevents palette flicker.
contact=Image.new('RGB',(W,H*3))
for n,idx in enumerate((0,24,60)): contact.paste(frames[idx],(0,n*H))
palette=contact.quantize(colors=255,dither=Image.Dither.NONE)
quantized=[f.quantize(palette=palette,dither=Image.Dither.NONE) for f in frames]
# 80/80/90ms cycle is exactly 12fps over the 8-second loop.
durations=[80,80,90]*32
deltas=[quantized[0]]
previous=np.asarray(quantized[0])
for frame in quantized[1:]:
    current=np.asarray(frame)
    delta=current.copy()
    delta[current==previous]=255
    image=Image.fromarray(delta,mode='P')
    image.putpalette(palette.getpalette())
    deltas.append(image)
    previous=current
deltas[0].save(assets/'hero-dragon.gif',save_all=True,append_images=deltas[1:],duration=durations,loop=0,optimize=False,disposal=1,transparency=255)
print('Rendered',len(frames),'frames',sum(durations),'ms',W,H)
