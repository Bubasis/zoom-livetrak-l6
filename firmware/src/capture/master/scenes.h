#ifndef L6_SCENES_H
#define L6_SCENES_H
#include <stdint.h>
void sc_init(void);
void sc_handle(uint32_t*);
void sc_refresh(void);
void sc_save(uint32_t);
int32_t sc_recall(uint32_t);
void sc_led(uint32_t,uint32_t,uint32_t);
uint32_t sc_record_valid(const volatile uint8_t*,uint32_t);
#endif
