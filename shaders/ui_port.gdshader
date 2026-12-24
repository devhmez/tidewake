shader_type canvas_item;
// A brass porthole with the rival's face behind the glass.
uniform sampler2D scene : source_color, filter_linear, hint_default_black;
uniform vec3 ring : source_color = vec3(1.0, 0.58, 0.48);
uniform float lit = 0.0;

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float px = fwidth(r) * 1.1;
	vec3 col = texture(scene, UV).rgb;
	col *= 1.0 - smoothstep(0.45, 0.92, r) * 0.55;
	// One soft reflection keeps it reading as glass.
	col += vec3(0.10, 0.13, 0.18) * smoothstep(0.55, 0.0, length(p - vec2(-0.42, -0.5)));
	float light = 0.5 + 0.5 * dot(normalize(p + 0.0001), normalize(vec2(-0.6, -0.8)));
	vec3 brass = mix(vec3(0.42, 0.27, 0.10), vec3(0.97, 0.79, 0.46), light);
	float band = smoothstep(0.80 - px, 0.80 + px, r);
	float groove = 1.0 - smoothstep(0.012, 0.012 + px, abs(r - 0.885));
	vec3 rim = brass * (1.0 - groove * 0.55);
	float a = atan(p.y, p.x);
	float rivet = length(vec2(r - 0.885, (fract(a / TAU * 8.0) - 0.5) * TAU / 8.0 * 0.885));
	rim = mix(rim, brass * 1.25, 1.0 - smoothstep(0.045, 0.045 + px, rivet));
	col = mix(col, rim, band);
	float seat = 1.0 - smoothstep(0.0, 0.05 + px, abs(r - 0.79));
	col = mix(col, ring * (0.7 + lit * 0.9), seat * (0.35 + lit * 0.65));
	float halo = (1.0 - smoothstep(0.96, 1.0, r));
	COLOR = vec4(col, halo);
}
