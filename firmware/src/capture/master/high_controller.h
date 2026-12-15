#ifndef L6_HIGH_CONTROLLER_H
#define L6_HIGH_CONTROLLER_H
#include <stdint.h>
#define CP_EVENT 0x4c364350u
#define CP_RX 0x4c364352u
#define CP_TOGGLE 0x4c364354u
uint32_t cp_knob_setting(uint32_t ch);
uint32_t cp_knob_edit(uint32_t ch,int32_t delta);
void cp_init(void);
void cp_defaults(void);
void cp_store_assignments(void);
void cp_poll(void);
void cp_handle(uint32_t*);
uint32_t cp_query(const uint8_t*);
#endif
