#version 330
in vec2 pos;
out vec4 frag;
uniform sampler2D first;
uniform sampler2D second;
uniform sampler2D grain;
uniform float t;
uniform float frozen;
uniform float blend;
uniform float direction;
uniform float roll;
float mist(vec2 p){
    vec2 v=p*vec2(.007,.011);
    return .53*texture(grain,v).r+.28*texture(grain,2.75*v).r
           +.13*texture(grain,v*6.5).r+.06*texture(grain,v*17.).r;
}
void main(){
    float time=t*(1.-clamp(frozen,0.,1.));
    vec2 p=pos-.5;
    float focus=1.-4.*(blend-.5)*(blend-.5);
    vec2 xy=mat2(cos(roll),-sin(roll),sin(roll),cos(roll))*p+.5;
    float swath=direction*p.y-.26*p.x;
    float n=mist(xy*2.+vec2(.15*time,-blend*.35));
    vec3 c=texture(first,xy).rgb;
    if(focus>.00001){
        float h=blend*2.4-1.2+swath+.67*(n-.5);
        vec3 b=texture(second,xy).rgb;
        for(int k=1;k<=6;k++){
            vec2 offset=vec2(.0009,-.003*direction)*float(k)*focus;
            c+=texture(first,xy+offset).rgb;
            b+=texture(second,xy+offset).rgb;
        }
        c=mix(c/7.,b/7.,smoothstep(-.18,.18,h));
        float bank=exp(-16.*h*h);
        vec3 cloud=mix(vec3(.016,.086,.104),vec3(.48,.68,.68),smoothstep(.24,.79,n));
        c=mix(c,cloud,.95*bank);
        c+=vec3(.98,.67,.31)*exp(-240.*h*h)*max(0.,n-.3)*.68;
    }
    float v=smoothstep(.22,.8,length(p*vec2(1.,.86)));
    c*=1.-.47*v;
    c+=vec3(.12,.20,.18)*smoothstep(.48,.89,n)*.23;
    c*=1.-.51*smoothstep(.63,.83,pos.y);
    c+=vec3(.003,.009,.014);
    frag=vec4(c,1);
}
