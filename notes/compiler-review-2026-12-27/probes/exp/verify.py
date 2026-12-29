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
loc=g("GetUniformLocation",I,I,S)(program,b'u_gain')
assert loc>=0
g("Disable",None,I)(0x0bd0)
for gain in [-4.,-1.,0.,1.,4.]:
    g("Uniform1f",None,I,F)(loc,gain)
    g("DrawArrays",None,I,I,I)(4,0,3)
    buf=(c.c_ubyte*(4*w*h))()
    g("ReadPixels",None,I,I,I,I,I,I,P)(0,0,w,h,0x1908,0x1401,buf)
    assert g("GetError",I)()==0
    expected=[round(255*min(1.,math.exp((2*(i+.5)/w-1)*gain))) for i in range(w)]
    err=max(abs(buf[4*i+j]-expected[i]) for i in range(w) for j in range(3))
    print('gain', gain,'worst absolute byte error',err,'red',list(buf[::4]))
    assert err<=1 and all(alpha==255 for alpha in buf[3::4])
