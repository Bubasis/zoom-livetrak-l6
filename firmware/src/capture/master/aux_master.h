#ifndef L6_AUX_MASTER_H
#define L6_AUX_MASTER_H
#include <stdint.h>
#define AM_QUERY 0x4c36414du
float am_factor(void);
void am_refresh(uint32_t);
void am_mode_changed(void);
void am_reply(uint32_t);
uint32_t am_query(const uint8_t*);
#endif
