import ctypes as c
import math
import pathlib
import sys
import hashlib
egl=c.CDLL('libEGL.so.1')
gl=c.CDLL('libGLESv2.so.2')
I=c.c_int
P=c.c_void_p
F=c.c_float
S=c.c_char_p
by=c.byref
def bind(lib, name, result, *args):
    f=getattr(lib,name)
    f.argtypes=args
    f.restype=result
    return f
def e(name,result,*args): return bind(egl,'egl'+name,result,*args)
def g(name,result,*args): return bind(gl,'gl'+name,result,*args)
def attrs(*arr): return (I*(len(arr)+1))(*arr,0x3038)
w,h=16,1
d=e("GetDisplay",P,P)(None)
assert d and e("Initialize",I,P,P,P)(d,None,None)
assert e("BindAPI",I,I)(0x30a0)
config=P()
count=I()
assert e("ChooseConfig",I,P,P,P,I,P)(d,attrs(0x3033,1,0x3040,64,0x3024,8,0x3023,8,0x3022,8,0x3021,8),by(config),1,by(count)) and count.value==1
surface=e("CreatePbufferSurface",P,P,P,P)(d,config,attrs(0x3057,w,0x3056,h))
ctx=e("CreateContext",P,P,P,P,P)(d,config,None,attrs(0x3098,3))
assert surface and ctx and e("MakeCurrent",I,P,P,P,P)(d,surface,surface,ctx)
for op in (0x1f01,0x1f02):
    print(g('GetString',S,I)(op).decode())
def check(kind,handle,op):
    ok=I()
    g("Get"+kind+"iv",None,I,I,P)(handle,op,by(ok))
    if not ok.value:
        log=c.create_string_buffer(4096)
        g("Get"+kind+"InfoLog",None,I,I,P,P)(handle,len(log),None,log)
        raise ValueError(log.value)
def compile_glsl(kind,src):
    h=g("CreateShader",I,I)(kind)
    g("ShaderSource",None,I,I,P,P)(h,1,by(S(src)),None)
    g("CompileShader",None,I)(h)
    check("Shader",h,0x8b81)
    return h
vertex=pathlib.Path('fullscreen.vert').read_bytes()
program=g("CreateProgram",I)()
g("AttachShader",None,I,I)(program,compile_glsl(0x8b31,vertex))
if len(sys.argv)==1: sys.exit(0)
fragment=pathlib.Path(sys.argv[1]).read_bytes()
print('fragment',hashlib.sha256(fragment).hexdigest())
g("AttachShader",None,I,I)(program,compile_glsl(0x8b30,fragment))
g("LinkProgram",None,I)(program)
check("Program",program,0x8b82)
g("UseProgram",None,I)(program)
g("Viewport",None,I,I,I,I)(0,0,w,h)

import random
frame=I()
texture=I()
g("GenTextures",None,I,P)(1,by(texture))
g("BindTexture",None,I,I)(0xde1,texture)
g("TexStorage2D",None,I,I,I,I,I)(0xde1,1,0x8814,1,1)
g("GenFramebuffers",None,I,P)(1,by(frame))
g("BindFramebuffer",None,I,I)(0x8d40,frame)
g("FramebufferTexture2D",None,I,I,I,I,I)(0x8d40,0x8ce0,0xde1,texture,0)
assert g('CheckFramebufferStatus',I,I)(0x8d40)==0x8cd5
g('Viewport',None,I,I,I,I)(0,0,1,1)
def loc(key):
    l=g('GetUniformLocation',I,I,S)(program,('u_'+key).encode())
    assert l>=0,key
    return l
def execute(a,b,x,back=0,expected=True):
    for prefix,vec in zip(('first','second','x'),(a,b,x)):
        for j in [0,1]:
            g('Uniform4f',None,I,F,F,F,F)(loc(prefix+str(j)),*vec[4*j:4*j+4])
    g('Uniform1f',None,I,F)(loc('inverse'),back)
    out=[]
    for j in [0,1,2]:
        g('Uniform1f',None,I,F)(loc('page'),j)
        g('DrawArrays',None,I,I,I)(4,0,3)
        buf=(F*4)()
        g('ReadPixels',None,I,I,I,I,I,I,P)(0,0,1,1,0x1908,0x1406,buf)
        assert g('GetError',I)()==0
        assert buf[3]==float(expected),(j,list(buf))
        if expected: assert all(map(math.isfinite,buf))
        out.extend(buf[:3])
    if expected: assert out[8]==0
    return out[:8]
def ref(n,x):
    coeff=2*math.fsum(u*v for u,v in zip(n,x))/math.fsum(u*u for u in n)
    return [u-coeff*v for u,v in zip(x,n)]
def err(v,x): return max(abs(i-j) for i,j in zip(v,x))
r=random.Random(20261227)
def vec():return [F(r.uniform(-1,1)).value for _ in range(8)]
errors=[0]*5
bad_order=0
for i in range(64):
    a,b,x=vec(),vec(),vec()
    y=execute(a,b,x)
    z=execute(a,b,y,1)
    identical=execute(a,a,x)
    scaled=execute([v*2**-50 for v in a],[v*2**50 for v in b],x)
    reverse=execute(a,b,x,1)
    expected=ref(b,ref(a,x))
    if err(reverse,expected)>1e-5: bad_order+=1
    for j,v in enumerate([err(y,expected),err(z,x),err(identical,x),err(scaled,y),err(reverse,ref(a,ref(b,x)))]):
        assert v<1e-5,(i,j,v)
        errors[j]=max(errors[j],v)
zeros=[0.]*8
execute(zeros,b,x,0,False)
execute(a,zeros,x,1,False)
assert bad_order==64
print('64 input sets. Max component errors (forward, round trip, identity, rescaling, inverse)',errors)
print('Two zero normals invalid on all pages. Wrong order rejected on',bad_order,'sets.')
