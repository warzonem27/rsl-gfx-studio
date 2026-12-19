# Dump every pixel layer of a PSD/PSB to PNG (RGBA), for rebuilding templates from designers' files.
import struct,sys,os
import numpy as np
from PIL import Image
def unrle(src,rows,w,L):
    cnt=[struct.unpack('>I' if L==8 else '>H',src[i*(4 if L==8 else 2):(i+1)*(4 if L==8 else 2)])[0] for i in range(rows)]
    p=rows*(4 if L==8 else 2);out=bytearray()
    for c in cnt:
        row=bytearray();e=p+c
        while p<e:
            n=src[p];p+=1
            if n<128:row+=src[p:p+n+1];p+=n+1
            elif n>128:row+=bytes([src[p]])*(257-n);p+=1
        out+=row[:w].ljust(w,b'\0')
    return bytes(out)
def dump(path,outdir):
    b=open(path,'rb').read();ver=struct.unpack('>H',b[4:6])[0];L=8 if ver==2 else 4
    p=26;cm=struct.unpack('>I',b[p:p+4])[0];p+=4+cm
    ir=struct.unpack('>I',b[p:p+4])[0];p+=4+ir
    p+=L;p+=L
    n=abs(struct.unpack('>h',b[p:p+2])[0]);p+=2
    recs=[]
    for i in range(n):
        t,l,bt,r=struct.unpack('>4i',b[p:p+16]);p+=16
        nc=struct.unpack('>H',b[p:p+2])[0];p+=2;ch=[]
        for k in range(nc):
            cid=struct.unpack('>h',b[p:p+2])[0];ln=struct.unpack('>Q' if L==8 else '>I',b[p+2:p+2+L])[0];ch.append((cid,ln));p+=2+L
        p+=12;el=struct.unpack('>I',b[p:p+4])[0];e=p+4
        ml=struct.unpack('>I',b[e:e+4])[0];mask=b[e+4:e+4+ml];e+=4+ml
        bl=struct.unpack('>I',b[e:e+4])[0];e+=4+bl
        nl=b[e];name=b[e+1:e+1+nl].decode('latin1')
        q=e+((1+nl+3)//4)*4;end=p+4+el
        while q<end-12:
            key=b[q+4:q+8];big=key.decode('latin1') in('LMsk','Lr16','Lr32','Layr','Mt16','Mt32','Mtrn','Alph','FMsk','lnk2','FEid','FXid','PxSD') and L==8
            ln=struct.unpack('>Q' if big else '>I',b[q+8:q+8+(8 if big else 4)])[0];d=b[q+8+(8 if big else 4):q+8+(8 if big else 4)+ln]
            if key==b'luni':k=struct.unpack('>I',d[:4])[0];name=d[4:4+2*k].decode('utf-16-be')
            q+=8+(8 if big else 4)+ln
        mrect=struct.unpack('>4i',mask[:16]) if ml>=16 else None
        recs.append((name,(l,t,r,bt),ch,mrect));p=end
    # channel image data
    for name,(l,t,r,bt),ch,mrect in recs:
        w,h=r-l,bt-t;planes={}
        for cid,ln in ch:
            comp=struct.unpack('>H',b[p:p+2])[0];data=b[p+2:p+ln];p+=ln
            if cid==-2 and mrect:mw,mh=mrect[3]-mrect[1],mrect[2]-mrect[0];ww,hh=mw,mh
            else:ww,hh=w,h
            if ww<=0 or hh<=0:continue
            raw=unrle(data,hh,ww,L) if comp==1 else data[:ww*hh] if comp==0 else None
            if raw is None or len(raw)<ww*hh:continue
            planes[cid]=np.frombuffer(raw,np.uint8)[:ww*hh].reshape(hh,ww)
        if 0 in planes and w>0 and h>0:
            a=planes.get(-1,np.full((h,w),255,np.uint8))
            im=np.dstack([planes[0],planes.get(1,planes[0]),planes.get(2,planes[0]),a])
            fn=os.path.join(outdir,''.join(c if c.isalnum() else '_' for c in name)[:40]+'_%d_%d.png'%(l,t))
            Image.fromarray(im,'RGBA').save(fn);print(fn,w,h)
if __name__=='__main__':dump(sys.argv[1],sys.argv[2])
