#version 330
in float strength;
in float leaf;
in float turn;
out vec4 frag;
uniform vec3 tint;
void main(){
    vec2 q=(gl_PointCoord-.5)*2.;
    if(leaf<.5) {
        float r=length(q);
        float glow=.31*exp(-4.*r)+.9*exp(-108.*r*r);
        frag=vec4(tint,glow*strength);
    } else {
        q=mat2(cos(turn),-sin(turn),sin(turn),cos(turn))*q;
        q.x/=.24+.18*cos(1.56*turn);
        float edge=1.-smoothstep(.88,1.,abs(q.x+.4*q.y*q.y)+1.25*q.y*q.y);
        vec3 leaf_tint=mix(vec3(.59,.135,.018), vec3(1.,.76,.26),.5+.5*sin(turn));
        frag=vec4(leaf_tint,edge*strength);
    }
}
