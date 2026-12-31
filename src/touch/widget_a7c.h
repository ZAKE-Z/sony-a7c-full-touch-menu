/* ILCE-7C. Only used with the exact library sets in widget_a7c.py.
 * viewUnified3/4/5 can be unloaded. Match two virtual methods on the top
 * view each time instead of caching their addresses. */
#define OBJ(x) (a7_obj + (x))
#define VU(x) (a7_view + (x))
#define CC_NODE(x) (a7_caution + (x))
#if A7C_WIDGET == 200
#include "vm_a7c.h"
#define A7_PRESS 0x61db95u
#define A7_MOVE 0x61dc51u
#define A7_RELEASE 0x61da89u
#define A7_SETTING 0xb132c0u
#define A7_TAB 0xb70e50u
#define A7_TAB_FN 0x7f8d49u
#define A7_FN 0x309118,0x219ee1,0x219f5d
#define A7_GEN_KEYBOARD 0x30ada8,0x23fd6d,0x23fda9
#define A7_KEYBOARD 0x30bce8,0x250215,0x250289
#define A7_PREFIX 0xe1ec0,0x85b91,0x85bc5
#define A7_SERVER 0xe5e30,0xb7761,0xb7795
#define A7_DELETE_SINGLE 0xbb1e0,0x84269,0x8429d
#define A7_DELETE_INDEX 0xbab00,0x81949,0x8197d
#define A7_DELETE_CONFIRM 0xbb5c8,0x87565,0x87599
#elif A7C_WIDGET == 203
#define A7_PRESS 0x61814du
#define A7_MOVE 0x618209u
#define A7_RELEASE 0x618041u
#define A7_SETTING 0xb15570u
#define A7_TAB 0xb72540u
#define A7_TAB_FN 0x7ff629u
#define A7_FN 0x309ef0,0x21d569,0x21d5e5
#define A7_GEN_KEYBOARD 0x30b950,0x241821,0x24185d
#define A7_KEYBOARD 0x30c890,0x251cc9,0x251d3d
#define A7_PREFIX 0xe2370,0x8972d,0x89761
#define A7_SERVER 0xe5e30,0xb78b1,0xb78e5
#define A7_DELETE_SINGLE 0xbb350,0x843c9,0x843fd
#define A7_DELETE_INDEX 0xbac70,0x81a7d,0x81ab1
#define A7_DELETE_CONFIRM 0xbb738,0x876d9,0x8770d
#define MT_SYS_GET_INST OBJ(0x617025)
#define MT_GET_POS OBJ(0x61730d)
#define MT_WGT_GET_LAYER OBJ(0x618d49)
#define MT_WGT_LOOKUP OBJ(0x5f05ef)
#define MT_WGT_IS_HIT OBJ(0x613375)
#define MT_WGT_INH_MODE OBJ(0x62cb0d)
#define MT_VIEW_ENTRY OBJ(0x139231)
#define MT_VIEW_GET_WGT OBJ(0x139719)
#define MT_GRID_GET_ITEM OBJ(0x138405)
#define MT_HM_IS_VALID OBJ(0x158e95)
#define MT_HM_SET_POS OBJ(0x159803)
#define MT_HM_SLOT OBJ(0x1454a90)
#define MT_VIEW_MGR_SLOT OBJ(0x148d34c)
#define MT_EVMGR_SLOT OBJ(0x148d210)
#define MT_OP_NEW OBJ(0x108c41)
#define MT_EV_CTOR OBJ(0x8a02e9)
#define MT_EVMGR_PUSH OBJ(0x8a1895)
#define MT_VT_MENU_TAB VU(A7_TAB)
#define MT_VT_VIEW_SETTING VU(A7_SETTING)
#define MT_MENU_BINDING VU(0x80090d)
#define MT_MENU_REFRESH VU(0x800ff9)
#define MT_MENU_REFRESH_TABS VU(0x801251)
#define MT_MENU_MAIN_STATE VU(0x7ff9d5)
#define MT_MENU_ENTER_SEL VU(0x8015bd)
#define MT_POPUP_OPEN VU(0x7e8fc1)
#define MT_POPUP_UP VU(0x800827)
#define MT_POPUP_DOWN VU(0x800851)
#define MT_POPUP_SET_ROW VU(0x7ea371)
#define MT_POPUP_GET_COUNT VU(0x7e9845)
#define MT_POPUP_APPLY VU(0x2e8565)
#define MT_VIEW_REFRESH_SEL VU(0x2dd523)
#define MT_VIEW_CLOSE_POPUP VU(0x2e0129)
#define MT_FN_EXISTS VU(0x4a487d)
#define MT_CHECK_FN_BTN VU(0x8274e1)
#define MT_CHECK_FN_BELT VU(0x838841)
#define MT_CAST_BELT VU(0x80a6f5)
#define MT_CAST_DATA_BELT VU(0x7fe259)
#define MT_CAST_ZAKO_BELT VU(0x8282d5)
#define MT_VT_SETTING_NODE CC_NODE(0xea8fd8)
#define MT_NODE_SEL_INDEX CC_NODE(0xac753d)
#define MT_NODE_IDX_CHILD CC_NODE(0xac74d9)
#define MT_NODE_SET_SEL_IDX CC_NODE(0xac7a0f)
#define MT_CHECK_CAT VU(0x857e45)
#define MT_CAT_INIT VU(0x857e51)
#define MT_CAT_UP VU(0x857c0d)
#define MT_CAT_DOWN VU(0x857c59)
#else
#error Unsupported ILCE-7C build
#endif
