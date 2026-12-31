/* Menu-only build: the input service, live view and playback remain stock. */
#include <stdint.h>
static uint32_t a7_obj, a7_view, a7_caution;
static int a7c_view_matches(uint32_t vt, uint32_t offset, uint32_t first, uint32_t second) {
    uint32_t base = vt - offset;
    const volatile uint32_t *table = (void *)vt;
    return vt > offset && !(base & 4095u) &&
           table[8] == base + first && table[9] == base + second;
}
#define ZV1_NATIVE 1
#define ZV1_WIDGET 1
#define MT_VM_A7C 1
#define MT_MAX_TABS 6u
#include "../mods/menu_touch_full/menu_touch_full.c"
typedef uint32_t (*dispatch)(void *, void *);
uint32_t mt_original_press(void *sys, void *msg) {
    return ((dispatch)OBJ(A7_PRESS))(sys, msg);
}
uint32_t mt_original_move(void *sys, void *msg) {
    return ((dispatch)OBJ(A7_MOVE))(sys, msg);
}
uint32_t mt_original_release(void *sys, void *msg) {
    return ((dispatch)OBJ(A7_RELEASE))(sys, msg);
}
#define obj a7_obj
#define view a7_view
#define caution a7_caution
#include "widget201.c"
