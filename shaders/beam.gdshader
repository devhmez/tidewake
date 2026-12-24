shader_type spatial;
// One arm of lighthouse light. A cone of air: densest along its axis, thinning
// with distance, with slow dust drifting through it.
render_mode blend_add, depth_draw_never, cull_back, unshaded, shadows_disabled;
uniform sampler2D drift_tex : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform vec3 tint : source_color = vec3(1.0, 0.86, 0.58);
uniform float power = 1.0;
varying float along;
varying vec3 world;
varying float broadside;

void vertex() {
	along = UV.y;
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	// Looking down the arm would show the cone's mouth; let it melt away instead.
	vec3 axis = normalize(MODEL_MATRIX[0].xyz);
	vec3 eye = normalize(CAMERA_POSITION_WORLD - MODEL_MATRIX[3].xyz);
	broadside = 1.0 - smoothstep(0.45, 0.80, abs(dot(axis, eye)));
}

void fragment() {
	float f = clamp(abs(dot(normalize(NORMAL), VIEW)), 0.0, 1.0);
	float soft = f * f * f;
	float fade = pow(1.0 - along, 1.7) * smoothstep(0.0, 0.05, along);
	float dust = texture(drift_tex, world.xz * 0.30 + vec2(TIME * 0.02, world.y * 0.4)).b;
	ALBEDO = tint * soft * fade * (0.55 + dust * 0.9) * 0.55 * power * mix(0.30, 1.0, broadside);
}
