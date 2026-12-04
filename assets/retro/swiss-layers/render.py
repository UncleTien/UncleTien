"""Render the Swiss footer using Pillow and NumPy. No network requests."""
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
import math

root=Path(__file__).resolve().parents[3]
layers=root/'assets/retro/swiss-layers'
output=root/'assets/retro'
base=Image.open(layers/'landscape.png').convert('RGB')
train=Image.open(layers/'train.png').convert('RGBA')
walk_frames=[Image.open(layers/f'walk-{i}.png').convert('RGBA') for i in range(4)]
# Alternate Caro's front and hind steps while preserving the painted torso and coat.
for gait,walk in enumerate(walk_frames):
    pixels_rgba=np.array(walk)
    legs=pixels_rgba[55:62,48:75].copy()
    pixels_rgba[55:62,48:75]=0
    step=(0,2,4,2)[gait]
    for row in range(7):
        shift=round(step*row/6)
        for x in range(27):
            target=x+shift if x<12 else x-shift
            if 0<=target<27 and legs[row,x,3]:
                pixels_rgba[55+row,48+target]=legs[row,x]
    walk_frames[gait]=Image.fromarray(pixels_rgba)

bar=Image.open(output/'footer.png').convert('RGB').crop((0,156,1056,210))
w,h=base.size
pixels=np.asarray(base)
yy,xx=np.indices((h,w))

# Masks follow the painted lake and the bright waterfall, keeping cliffs stationary.
lake_shape=Image.new('L',(w,h))
ImageDraw.Draw(lake_shape).polygon([(593,110),(1004,110),(1013,130),(950,138),(732,139),(543,131)],fill=255)
lake=(np.asarray(lake_shape)>0)&(pixels[:,:,2]>pixels[:,:,1]*.8)
falls=(xx>937)&(xx<974)&(yy>64)&(yy<111)&(pixels[:,:,2]>pixels[:,:,0]*.87)&(pixels[:,:,1]>145)&(pixels[:,:,2]>175)
windows=(xx>86)&(xx<162)&(yy>89)&(yy<120)&(pixels[:,:,0]>180)&(pixels[:,:,1]>90)&(pixels[:,:,2]<110)
grass=(yy>157)&(pixels[:,:,1]>pixels[:,:,0]*1.1)
occlusion=((xx<75)|(xx>1006))&(pixels[:,:,0]<100)&(pixels[:,:,1]>pixels[:,:,0]*1.06)
occlusion|=((xx>1035)&(xx<1055)&(yy>100))

frames=[]
for k in range(240):
    t=((k+80)%240)/240
    phase=t*2*math.pi
    arr=pixels.copy()
    # Lake texture moves by one or two pixels along shallow waves.
    water=pixels.copy()
    for y in range(110,140):
        shift=round(1.5*math.sin(phase*2+y*.8))
        water[y]=np.roll(pixels[y],shift,axis=0)
    arr[lake]=water[lake]
    # Bright water texture travels down the painted stream, not across the cliff.
    flow=((yy-round(t*144))%12<2).astype(float)*.18
    flow+=.035*(.5+.5*np.sin(phase*12-yy*.8))
    color=np.array([225,247,255],dtype=float)
    arr[falls]=np.clip(pixels[falls]*(1-flow[falls,None])+color*flow[falls,None],0,255).astype('uint8')
    # Subtle warm window light stays within the painted window pixels.
    arr[windows]=np.clip(pixels[windows].astype(float)*(1+.045*math.sin(phase)),0,255).astype('uint8')
    for y in range(158,h):
        shift=round(math.sin(phase+y*.5))
        row=np.roll(pixels[y],shift,axis=0)
        arr[y,grass[y]]=row[grass[y]]
    scene=Image.fromarray(arr)
    # Small cloud bands drift and return to their original positions at the seam.
    for box in [(303,7,560,26),(594,9,823,28)]:
        x0,y0,x1,y1=box
        patch=np.asarray(base.crop(box))
        shifted=np.roll(patch,round(3*math.sin(phase)),axis=1)
        blend=np.ones((y1-y0,x1-x0),dtype=float)
        blend[:2]*=np.array([.15,.65])[:,None]
        blend[-2:]*=np.array([.65,.15])[:,None]
        blend[:,:3]*=np.array([.1,.4,.7])[None,:]
        blend[:,-3:]*=np.array([.7,.4,.1])[None,:]
        mixed=patch*(1-blend[:,:,None])+shifted*blend[:,:,None]
        scene.paste(Image.fromarray(mixed.astype('uint8')),(x0,y0))
    # Hinge the flag cloth to the fixed pole; let the free edge flutter in wind.
    flag_box=(167,77,184,94)
    cloth=np.asarray(base.crop(flag_box)).copy()
    red=(cloth[:,:,0]>130)&(cloth[:,:,0]>cloth[:,:,1]*1.3)&(cloth[:,:,0]>cloth[:,:,2]*1.1)
    white=(cloth.min(axis=2)>175)
    cloth_alpha=(red|white).astype('uint8')*255
    cleared=np.asarray(scene).copy()
    region=cleared[77:94,167:184]
    background=np.repeat(pixels[77:94,188:189],17,axis=1)
    region[cloth_alpha>0]=background[cloth_alpha>0]
    scene=Image.fromarray(cleared).convert('RGBA')
    flag_arr=np.zeros((23,17,4),dtype='uint8')
    for x in range(17):
        dy=round(2.5*math.sin(phase*5-x*.4)*x/16)
        flag_arr[3+dy:20+dy,x,:3]=cloth[:,x]
        flag_arr[3+dy:20+dy,x,3]=cloth_alpha[:,x]
    scene.alpha_composite(Image.fromarray(flag_arr),(167,74))
    # Two train passes per loop, with the walkers initially ahead.
    train_phase=((k+24)%120)/120
    train_x=round(-train.width+(w+train.width)*train_phase)
    scene=scene.convert('RGBA')
    scene.alpha_composite(train,(train_x,139-(train.height-1)))
    # Foreground fir branches and trunks hide the passing carriages at the edges.
    scene=Image.composite(base.convert('RGBA'),scene,Image.fromarray(occlusion.astype('uint8')*255))
    # Gait keys and translation move all three companions together across the meadow.
    gait=(k%10)*4//10
    walkers=walk_frames[gait]
    walk_phase=((k+100)%240)/240
    walk_x=round(-walkers.width+(w+walkers.width)*walk_phase)
    scene.alpha_composite(walkers,(walk_x,h-walkers.height-2))
    scene=Image.composite(base.convert('RGBA'),scene,Image.fromarray(occlusion.astype('uint8')*255))
    frame=Image.new('RGB',(w,h+54))
    frame.paste(scene.convert('RGB'),(0,0))
    frame.paste(bar,(0,h))
    frames.append(frame)

frames[0].save(output/'footer-swiss.png',optimize=True)
sample=Image.new('RGB',(w,(h+54)*3))
for i,k in enumerate((0,80,160)):sample.paste(frames[k],(0,i*(h+54)))
palette=sample.quantize(colors=255,dither=Image.Dither.NONE)
indexed=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in frames]
delta=[indexed[0]]
previous=np.asarray(indexed[0])
for im in indexed[1:]:
    current=np.asarray(im)
    change=current.copy()
    change[current==previous]=255
    item=Image.fromarray(change,mode='P')
    item.putpalette(palette.getpalette())
    delta.append(item)
    previous=current
delta[0].save(output/'footer-swiss.gif',save_all=True,append_images=delta[1:],duration=[80,80,90]*80,loop=0,optimize=False,disposal=1,transparency=255)
print('Swiss footer',w,h+54,'240 frames, 20 seconds')
