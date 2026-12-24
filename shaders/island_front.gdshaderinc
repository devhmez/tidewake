// Wet or dry, shared by every island material. A change is a front that leaves one
// point and sweeps out. Fronts stack, so a new change can start over a running one
// and every point stays continuous.
uniform float base_wet = 0.0;   // state underneath the running fronts
uniform vec4 front_at[3];       // x, z, seconds since start (below zero: unused), target
uniform vec4 front_run[3];      // reach, sweep seconds, local seconds, delay scale
uniform float clock = 0.0;      // ambient time; slows down while the board is calmed
uniform float motion = 1.0;     // ambient amplitude
uniform float fade_only = 0.0;  // 1: states cross-fade in place, nothing travels or flashes

float front_step(int i, vec2 at, float delay) {
	float d = clamp(distance(at, front_at[i].xy) / front_run[i].x, 0.0, 1.0);
	return clamp((front_at[i].z - front_run[i].y * pow(d, 1.12) - delay * front_run[i].w) / front_run[i].z, 0.0, 1.0);
}

// 1 while a flood is passing a point, 0 while it drains or rests.
float surge_at(vec2 at) {
	float s = 0.0;
	for (int i = 0; i < 3; i++) {
		if (front_at[i].z >= 0.0) {
			float k = front_step(i, at, 0.0);
			s = mix(s, front_at[i].w * step(k, 0.999), step(0.001, k));
		}
	}
	return s * (1.0 - fade_only);
}

// 0 dry to 1 wet at an island-local point, `delay` seconds behind the front.
float wet_at(vec2 at, float delay) {
	float w = base_wet;
	for (int i = 0; i < 3; i++) {
		if (front_at[i].z >= 0.0) {
			w = mix(w, front_at[i].w, front_step(i, at, delay));
		}
	}
	return w;
}
