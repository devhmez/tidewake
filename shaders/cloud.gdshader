shader_type spatial;
// Cotton-wool storm cloud for Cloudburst. Fades by dithering, so it stays opaque and cheap.
render_mode diffuse_lambert_wrap, specular_disabled;

instance uniform float fade = 0.0;
instance uniform float charge = 0.0;

void vertex() {
	float w = sin(VERTEX.x * 9.0 + TIME * 2.1) * sin(VERTEX.y * 8.0 + TIME * 1.4) * sin(VERTEX.z * 10.0);
	VERTEX += NORMAL * w * 0.035;
}

void fragment() {
	float d = fract(52.98 * fract(dot(floor(FRAGCOORD.xy), vec2(0.0671, 0.00583))));
	if (d >= fade) {
		discard;
	}
	float up = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y * 0.5 + 0.5;
	ALBEDO = mix(vec3(0.07, 0.11, 0.22), vec3(0.40, 0.50, 0.68), smoothstep(0.15, 1.0, up));
	ROUGHNESS = 1.0;
	EMISSION = vec3(0.35, 0.75, 1.0) * charge * (1.0 - up) * 0.6;
}
