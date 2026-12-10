"""Aligned supersampled coverage for compiled-font research, no binary threshold."""
import numpy as np
from PIL import Image,ImageDraw


def render_coverage_pair(font,pair,size,advance,samples=4):
    width,height=round(size*3.3),round(size*2.)
    baseline=round(size*1.35);origin=round(size*.6)
    masks=[]
    for char,offset in zip(pair,(0,advance)):
        image=Image.new('L',(width*samples,height*samples))
        ImageDraw.Draw(image).text(((origin+offset)*samples,baseline*samples),char,font=font,fill=255,anchor='ls')
        high=np.asarray(image,dtype=float)/255
        masks.append(high.reshape(height,samples,width,samples).mean(axis=(1,3)))
    yy,xx=np.where((masks[0]+masks[1])>0)
    top=max(0,min(yy.min(),baseline-round(size*.7))-2)
    bottom=min(height,max(yy.max()+1,baseline)+2)
    left=max(0,xx.min()-2);right=min(width,xx.max()+3)
    return [m[top:bottom,left:right] for m in masks],(baseline-round(size*.7)-top,baseline-top)
