// Sets a picture into a card: rounded, shaded at the edge, with a thin brass rim.
vec4 mount(vec3 picture, vec2 px, vec2 box) {
	vec2 p = px - box * 0.5;
	vec2 k = abs(p) - box * 0.5 + 6.0;
	float d = length(max(k, 0.0)) + min(max(k.x, k.y), 0.0) - 5.0;
	float aa = max(fwidth(d), 0.001);
	float inner = smoothstep(-9.0, 0.0, d + max(0.0, -p.y / box.y) * 3.0);
	vec3 c = mix(picture, vec3(0.03, 0.05, 0.10), inner * 0.55);
	vec3 metal = vec3(0.79, 0.59, 0.29) * mix(0.7, 1.25, px.y / box.y);
	c = mix(c, metal, smoothstep(-1.6 - aa, -1.6 + aa, d));
	return vec4(c, 1.0 - smoothstep(-aa, aa, d));
}
