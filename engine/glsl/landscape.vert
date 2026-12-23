#version 330
in vec2 uv;
out vec2 tex;
uniform vec3 eye;
uniform int scene;
uniform float aspect;

float mound(vec2 p, vec2 c, vec2 r) {
    vec2 a=(p-c)/r;
    return exp(-dot(a,a));
}

void main(){
    // A perspective grid profiles the illustrated landmarks at varying distances.
    // Project the pigment from the original optical centre onto this relief.
    vec2 p=uv-.5;
    float d=1.13;
    if(scene==0){
        d-=.31*mound(uv,vec2(.58,.48),vec2(.38,.26));
        d-=.17*mound(uv,vec2(.2,.48),vec2(.16,.18));
        d-=.23*mound(uv,vec2(.50,.22),vec2(.60,.13));
    } else if(scene==1){
        d-=.32*mound(uv,vec2(.45,.49),vec2(.60,.20));
        d-=.24*smoothstep(.49,.9,uv.y);
    } else if(scene==2){
        d-=.35*mound(uv,vec2(.66,.46),vec2(.51,.3));
        d-=.24*smoothstep(.78,1.,uv.x);
    } else {
        d-=.19*smoothstep(.2,.72,uv.y);
        d-=.2*smoothstep(.72,.94,uv.y);
        d-=.18*mound(uv,vec2(.2,.31),vec2(.2,.23));
    }
    vec3 world=vec3(p*d,d);
    vec3 v=world-eye;
    gl_Position=vec4(v.xy*2.,v.z*.5-.25,v.z);
    tex=vec2(.5+p.x*aspect,uv.y);
}
