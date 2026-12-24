shader_type canvas_item;
// A card painting in its mount, in one draw.
#include "res://shaders/ui_mount.gdshaderinc"
uniform vec2 size = vec2(212.0, 108.0);
varying vec2 px;
void vertex() {
	px = VERTEX;
}
void fragment() {
	COLOR = mount(texture(TEXTURE, UV).rgb, px, size) * vec4(COLOR.rgb, COLOR.a);
}
