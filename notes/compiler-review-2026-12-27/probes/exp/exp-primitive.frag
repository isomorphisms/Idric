#version 300 es
precision highp float;
precision highp int;

in vec2 v_uv;
uniform float u_gain;
layout(location = 0) out vec4 _idris_fragColor;

void main() {
  float _idris_t0 = v_uv.x;
  float _idris_t1 = (_idris_t0 * u_gain);
  float _idris_t2 = exp(_idris_t1);
  vec4 _idris_t3 = vec4(_idris_t2, _idris_t2, _idris_t2, 1.0);
  _idris_fragColor = _idris_t3;
}

