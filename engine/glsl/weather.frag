#version 330
in float depth;
in float tilt;
out vec4 frag;
uniform float rain;
uniform float power;
void main(){
    vec2 q=(gl_PointCoord-.5)*2.;
    if(rain>.5){
        float s=(1.-smoothstep(0.,.043,abs(q.x-.21*q.y)))*(1.-abs(q.y));
        frag=vec4(.83,.90,.89,s*power*.41);
    } else {
        q=mat2(cos(tilt),-sin(tilt),sin(tilt),cos(tilt))*q;
        float d=length(q);
        float lantern=1.-smoothstep(.15,.17,max(abs(q.x)*(1.+.2*q.y),abs(q.y)*.69));
        float shine=exp(-3.45*d);
        float fire=exp(-11.*length(q+vec2(0.,.11)));
        vec3 c=vec3(.97,.32,.055)+vec3(.1,.4,.08)*shine+vec3(.4,.5,.5)*fire;
        frag=vec4(c,power*(lantern+shine)*smoothstep(.22,.62,depth));
    }
}
