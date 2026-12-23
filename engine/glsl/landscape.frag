#version 330
in vec2 tex;
out vec4 frag;
uniform sampler2D art;
uniform float t;
uniform float frozen;
uniform int scene;
void main(){
    float time=t*(1.-clamp(frozen,0.,1.));
    vec3 c=texture(art,tex).rgb;
    float light=smoothstep(.42,.95,dot(c,vec3(.5,.45,.05)));
    float ray=sin(tex.x*38.+tex.y*24.-time*1.3);
    float gilding=pow(.5+.5*ray,5.)*(.65+.35*sin(time*.94));
    c+=light*vec3(.15,.105,.042)*gilding;
    if(scene==3 && tex.y>.36){
        // Reflections scintillate independently of the architecture.
        c+=vec3(.2,.105,.03)*light*sin(583.*tex.y+21.*tex.x+5.*time)*smoothstep(.37,.74,tex.y);
    }
    frag=vec4(c,1);
}
