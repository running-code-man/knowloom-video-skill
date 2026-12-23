#version 330
in vec2 uv;
out vec2 pos;
void main(){
    pos=uv;
    gl_Position=vec4(uv*2.-1.,0.,1.);
}
