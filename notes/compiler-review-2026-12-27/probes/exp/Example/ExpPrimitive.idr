module Example.ExpPrimitive

import Shader.Source

%default total

||| Keep the exponent dependent on both a varying and a uniform.
%export "glsles:fragment|v_uv=in,u_gain=uniform"
exp_primitive : ShaderFloatTuple 2 -> Double -> ShaderFloatTuple 4
exp_primitive uv gain =
  let value = expF (x uv * gain)
   in vec4 value value value 1.0

main : IO ()
main = pure ()
