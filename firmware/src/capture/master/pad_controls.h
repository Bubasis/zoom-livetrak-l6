#ifndef L6_PAD_CONTROLS_H
#define L6_PAD_CONTROLS_H
#include <stdint.h>
#define PC_TICK 0x4c365054u
#define PC_SELECTION 0x4c365053u
#define PC_QUERY 0x4c365051u
void pc_init(void);
void pc_poll(void);
void pc_handle(uint32_t*);
void pc_refresh(void);
void pc_ring_overlay(uint32_t);
void pc_reset(void);
void pc_page_changed(void);
uint32_t pc_custom(void);
uint32_t pc_muted(void);
uint32_t pc_overlay(void);
uint32_t pc_point(uint32_t);
uint32_t pc_record_valid(const volatile uint8_t*);
uint32_t pc_query(const uint8_t*);
void pc_mute_led(uint32_t,uint32_t);
void pc_pad_led(uint32_t,uint32_t,uint32_t);
#endif
