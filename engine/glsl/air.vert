#version 330
in vec3 seed;
uniform float t;
uniform float flight;
uniform float season;
out float strength;
out float leaf;
out float turn;
void main(){
    float i=float(gl_VertexID);
    leaf=step(643.,i);
    float rise=fract(seed.y+t*(.009+seed.z*.022)+.13*flight);
    float z=mod(seed.z*2.-flight*.29-t*.043,2.)+.16;
    float x=seed.x+.033*sin(t*.91+i*91.)+.02*cos(flight);
    turn=t*(.8+seed.z)+i*29.;
    vec2 world=vec2(x, mix(1.-rise, rise,leaf))-.5;
    gl_Position=vec4(2.*world,0.,z);
    strength=(.26+.65*pow(abs(sin(i*213.+t*(.65+seed.x))),3.))*smoothstep(.17,.38,z)*(1.-smoothstep(1.76,2.15,z));
    if(leaf>.5) strength*=season;
    gl_PointSize=(leaf>.5 ? 42. : 19.)/z;
}
