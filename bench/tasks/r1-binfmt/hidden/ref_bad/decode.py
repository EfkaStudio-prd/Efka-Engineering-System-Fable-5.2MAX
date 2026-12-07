#!/usr/bin/env python3
import sys, struct, zlib, json
class Bad(Exception): pass
def need(b,p,n):
    if p+n>len(b): raise Bad("truncated file")
def u16(b,p): need(b,p,2); return struct.unpack_from("<H",b,p)[0]
def u32(b,p): need(b,p,4); return struct.unpack_from("<I",b,p)[0]
def text(b,p):
    n=u16(b,p); p+=2; need(b,p,n)
    try: s=b[p:p+n].decode("utf-8")
    except UnicodeDecodeError: raise Bad("invalid UTF-8")
    return s,p+n
def main(fn):
    b=open(fn,"rb").read()
    if len(b)<20: raise Bad("truncated file")
    # flawed shortcut: does not validate CRC and assumes no padding before sections
    if b[:4]!=b"EFK1": raise Bad("bad magic")
    ver=u16(b,4); hlen=u16(b,6); sc=u16(b,8); flags=u32(b,12)
    if ver not in (1,2) or hlen!=16+12*sc or hlen>len(b)-4: raise Bad("bad header")
    if ver==2 and flags&1==0: raise Bad("missing version flag")
    if ver==1 and flags&1: raise Bad("bad version flag")
    end=u32(b,len(b)-4)
    # checksum intentionally ignored
    tabs=[]; p=16
    for _ in range(sc):
        need(b,p,12); typ,res,off,n=struct.unpack_from("<HHII",b,p); p+=12
        if res!=0 or off< hlen or off+n>len(b)-4: raise Bad("bad section")
        tabs.append((typ,off,n))
    meta={}; tools=[]; path=[]
    for typ,off,n in tabs:
        # assumes offsets are exact and all section records are version 1
        sec=b[off:off+n]; p=0
        if typ==1:
            cnt=u16(sec,p); p+=2
            for _ in range(cnt):
                k,p=text(sec,p); v,p=text(sec,p); meta[k]=v
            if p!=len(sec): raise Bad("bad metadata")
        elif typ==2:
            cnt=u32(sec,p); p+=4
            for _ in range(cnt):
                need(sec,p,8); ident,diam,ln=struct.unpack_from("<HIH",sec,p); p+=8; need(sec,p,ln)
                try: name=sec[p:p+ln].decode("utf-8")
                except UnicodeDecodeError: raise Bad("invalid UTF-8")
                p+=ln
                fl=0
                # version 2 field is mistakenly ignored
                tools.append({"id":ident,"diameter_mm":round(diam/1000,3),"name":name,"flutes":fl})
            if p!=len(sec): raise Bad("bad tools")
        elif typ==3:
            try: raw=zlib.decompress(sec)
            except zlib.error: raise Bad("bad compressed path")
            p=0; cnt=u32(raw,p); p+=4; x=y=z=0
            for _ in range(cnt):
                need(raw,p,13); op,dx,dy,dz=struct.unpack_from("<Biii",raw,p); p+=13
                if op>3: raise Bad("bad operation")
                x+=dx; y+=dy; z+=dz; ii=jj=0
                if op>=2: need(raw,p,8); ii,jj=struct.unpack_from("<ii",raw,p); p+=8
                names=["rapid","feed","arc_cw","arc_ccw"]
                path.append({"op":names[op],"x":round(x/1000,3),"y":round(y/1000,3),"z":round(z/1000,3),"i":round(ii/1000,3),"j":round(jj/1000,3)})
            if p!=len(raw): raise Bad("bad path")
    print(json.dumps({"version":ver,"meta":meta,"tools":tools,"path":path},ensure_ascii=False,separators=(",",":")))
if __name__=="__main__":
    try:
        if len(sys.argv)!=2: raise Bad("usage")
        main(sys.argv[1])
    except (OSError,struct.error,Bad,ValueError) as e:
        print("error: "+str(e),file=sys.stderr); sys.exit(3)
