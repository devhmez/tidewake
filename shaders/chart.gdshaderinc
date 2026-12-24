// The captain's chart as a function of table position, shared by the sheet and
// by the magnifier lying on it.
uniform sampler2D chart_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D lines_tex : hint_default_black, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D grain_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D drift_tex : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform vec3 gilt_color : source_color = vec3(0.86, 0.66, 0.36);
uniform vec3 ink_color : source_color = vec3(0.56, 0.67, 0.84);
uniform bool lite = false;    // cheaper sheet: one grain layer, no moving air
uniform float tone = 0.40;
uniform float air = 0.0;      // drifting clock, advanced by table_set.gd
uniform float cloud = 1.0;    // strength of the passing cloud shadow

const vec4 SHEET = vec4(-9.75, -9.6, 19.5, 18.0);

float sq(float x) { return x * x; }

// 0 over the board, 1 at the margins: line work steps back behind the pieces.
float margin(vec2 p) {
	float d = max(abs(p.x) - 7.3, abs(p.y + 0.2) - 3.9);
	return smoothstep(-0.7, 2.6, d);
}

float cloud_shadow(vec2 p) {
	if (lite) {
		return 1.0;
	}
	float c = texture(drift_tex, p * vec2(0.034, 0.042) + vec2(air * 0.0065, air * 0.0024)).r;
	return 1.0 - cloud * 0.42 * smoothstep(0.46, 0.74, c);
}

void read_chart(vec2 p, float texel, out vec3 col, out vec3 slope, out float gilt, out float grain) {
	vec2 uv = (p - SHEET.xy) / SHEET.zw;
	col = texture(chart_tex, uv).rgb;
	vec3 g = texture(grain_tex, p / 1.9).rgb;
	vec3 g2 = lite ? g : texture(grain_tex, p.yx / 7.3 + 0.37).rgb;
	grain = g.r;
	slope = vec3((g.g - 0.5) + (g2.g - 0.5) * 0.6, 0.0, (g.b - 0.5) + (g2.b - 0.5) * 0.6);
	// Candlelight range: the sheet stays well under the pieces in value.
	col = mix(vec3(dot(col, vec3(0.25, 0.5, 0.25))), col, 0.80) * tone;
	col *= 0.70 + g.r * 0.36 + g2.r * 0.24;
	vec3 d = (texture(lines_tex, uv).rgb - 0.5) * 0.16;
	vec3 cover = clamp(0.5 + d / texel, 0.0, 1.0);
	// Rubbed gilding: the grain and slow patches break up the strokes.
	float rub = smoothstep(0.18, 0.62, g.r * 0.45 + g2.r * 0.75);
	float m = margin(p) * mix(1.0, 0.55, smoothstep(3.0, 5.0, p.y));
	gilt = cover.r * rub * mix(0.13, 0.50, m);
	col = mix(col, gilt_color * 0.30, cover.b * mix(0.10, 0.32, m) * (0.5 + 0.5 * rub));
	col = mix(col, ink_color, cover.g * mix(0.035, 0.13, m) * (0.55 + 0.45 * rub));
	col = mix(col, gilt_color, gilt);
}
