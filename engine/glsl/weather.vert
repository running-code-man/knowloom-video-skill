#version 330
in vec3 seed;
uniform float t;
uniform float rain;
out float depth;
out float tilt;
void main(){
    float i = float(gl_VertexID);
    float z = .32+1.35*seed.z;
    depth=z;
    tilt = .18*sin(t*.92+i*16.);
    float age = t*(.044+.05*seed.z)+seed.y;
    vec2 wind = vec2(.025*sin(t*.72+i*8.),0);
    vec2 p;
    if (rain>.5) {
        age=t*(.96+seed.z*.63)+seed.y;
        p=fract(vec2(seed.x-t*.17,age));
        gl_PointSize=45./z;
    } else {
        p=vec2(seed.x,1.-fract(age))+wind;
        gl_PointSize=108./z;
    }
    gl_Position=vec4((p-.5)*2.,0.,z);
}
