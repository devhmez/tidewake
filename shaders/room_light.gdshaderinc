// The lamp room's one set of lights. Every room material includes this, and
// view/room.gd sets the same values on all of them, so the whole room turns together.
uniform vec3 c_lamp = vec3(0.0);     // oil lamp and candle on the table
uniform vec3 c_ember = vec3(0.0);    // stove door
uniform vec3 c_storm = vec3(0.0);    // hanging storm lantern
uniform vec3 c_left = vec3(0.0);     // sky through each window
uniform vec3 c_mid = vec3(0.0);
uniform vec3 c_right = vec3(0.0);
uniform vec3 c_lens = vec3(0.0);     // the great lens
uniform vec3 c_low = vec3(0.0);      // moon or sun coming straight in
uniform vec3 c_fill = vec3(0.0);     // soft light from the player's side
uniform vec3 haze = vec3(0.0);       // air between here and the far wall
uniform float clock = 0.0;
uniform float fire = 0.0;            // clock of everything that burns

const vec3 AXIS = vec3(0.0, 0.0, -4.0);
const float WALL = 26.0;
// Per window: angle, half width, spring of the arch.
const vec3 WIN[3] = vec3[3](vec3(-0.5308, 3.8, 6.9), vec3(0.0, 4.4, 8.0), vec3(0.5308, 3.8, 6.9));
const float SILL = -5.0;

// Where a ray from inside meets a cylinder round the room axis: angle and height.
vec2 room_hit(vec3 p, vec3 d, float r, out float t) {
	vec2 o = p.xz - AXIS.xz;
	float a = max(dot(d.xz, d.xz), 1e-5);
	float b = dot(o, d.xz);
	float c = dot(o, o) - r * r;
	t = (-b + sqrt(max(b * b - a * c, 0.0))) / a;
	vec3 h = p + d * t;
	return vec2(atan(h.x, AXIS.z - h.z), h.y);
}

// How far inside window k a wall point lies; `soft` widens the edge.
float in_window(int k, vec2 at, float soft) {
	vec3 w = WIN[k];
	float u = (at.x - w.x) * WALL;
	float up = max(at.y - w.z, 0.0);
	float d = w.y - length(vec2(u, up));
	d = min(d, at.y - SILL);
	return smoothstep(-soft, soft, d);
}

// What polished things see: the windows, the lamp, the lantern and candlelight behind the player.
vec3 room_mirror(vec3 p, vec3 r, float rough) {
	float t;
	vec2 at = room_hit(p, r, WALL, t);
	float soft = mix(0.5, 7.0, rough);
	vec3 c = c_left * in_window(0, at, soft) + c_mid * in_window(1, at, soft) + c_right * in_window(2, at, soft);
	c *= 0.75;
	float tight = mix(60.0, 7.0, rough);
	c += c_lamp * pow(max(dot(r, normalize(vec3(-8.95, 0.6, -4.75) - p)), 0.0), tight) * 1.6;
	c += c_storm * pow(max(dot(r, normalize(vec3(-8.2, 4.4, -19.0) - p)), 0.0), tight) * 1.2;
	c += c_lens * pow(max(dot(r, normalize(vec3(15.6, 3.0, -17.6) - p)), 0.0), tight * 0.5) * 0.8;
	c += c_lamp * (0.10 + 0.9 * pow(max(dot(r, normalize(vec3(-0.35, 0.45, 0.82))), 0.0), mix(18.0, 4.0, rough))) * 0.45;
	return c + c_fill * 0.25;
}
