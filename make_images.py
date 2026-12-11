import numpy as np
from PIL import Image, ImageDraw, ImageFilter
W,H=320,240; r=np.random.default_rng(1)
def scene():
    im=Image.new('L',(W,H),90); d=ImageDraw.Draw(im)
    d.rectangle([20,20,130,110],fill=200); d.ellipse([170,30,290,150],fill=40)
    d.polygon([(40,220),(110,130),(180,220)],fill=160)
    for x in range(200,300,8): d.line([x,170,x,220],fill=230,width=3)
    d.text((30,55),"SHARPNESS TEST",fill=20)
    return im
def save(a,n): Image.fromarray(np.clip(a,0,255).astype(np.uint8)).save(f'test_images/{n}.png')
s=np.array(scene(),float)
b=np.array(scene().filter(ImageFilter.GaussianBlur(2)),float)
save(b,'1_blurred')
save((b-128)*0.35+128,'2_low_contrast')
n=s.copy(); m=r.random(s.shape); n[m<0.03]=0; n[m>0.97]=255; save(n,'3_salt_pepper')
save(s+r.normal(0,22,s.shape),'4_gauss_noise')
y,x=np.mgrid[0:H,0:W]; bg=30+150*x/W+40*y/H
d=bg.copy()
for cy in range(25,H,38):
    for cx in range(25,W,42): d[(x-cx)**2+(y-cy)**2<=9]+=60
save(d,'5_bright_details_uneven')
t=Image.new('L',(W,H),0); dr=ImageDraw.Draw(t)
for i in range(10): dr.text((20,15+i*22),"morphology black-hat 0123456789 abcdef",fill=255)
save(bg+60-np.array(t)/255*70,'6_dark_text_uneven')
