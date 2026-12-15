/* SOUND PAD pot is an AUX output attenuator while custom pads are active.
 * No stored mixer/scene data is repurposed. Native pad level is held while
 * detached, and its current pot value is reapplied when returning to native pads. */
#include <stdint.h>
#include "stereo_service.h"
#include "stock.h"
#include "aux_master.h"
#include "pad_controls.h"
#include "../retention.h"
#define B 0x20010a48u
#define C 0x20016f68u
#define F(a) (*(volatile float*)(a))
#define TABLE ((const float*)0x8008c258u)
#define ORIGINAL_PAD ((void (*)(uint32_t,uint32_t))0x8000d7c1u)
#define POT ((uint32_t (*)(uint32_t))0x800085e9u)
#define SEND ((void (*)(const uint8_t*,uint32_t,uint32_t))0x80031649u)
extern uint32_t sa_ramp(volatile float*,uint32_t,void*,float);
KEEP uint32_t am_value;
/* Same taper as the native SOUND PAD pot, normalized so its full scale is
 * unity, never the native +10dB. Endpoints0/1 are exact silence. */
KEEP float am_factor(void) {return pc_muted()?0.0f:(pc_custom()?TABLE[127u-am_value]/TABLE[0]:1.0f);}
static void apply(uint32_t ramp) {
    for(uint32_t side=0;side<2;side++) {
        float target=F(C+0x1e8+4*side)*F(C+0x1f4+4*side)*F(C+0x1dc+4*side);
        volatile float *dst=(volatile float*)(B+0x6218+4*side);
        if(ramp)sa_ramp(dst,16,(void*)(B+0x622c+12*side),target);
        else *dst=target*am_factor();
    }
}
KEEP void am_reset(uint32_t ramp) {
    ((void (*)(uint32_t))0x8000d811u)(ramp);
    apply(ramp);
}
KEEP void am_pad(uint32_t value,uint32_t ramp) {
    am_value=value>127?127:value;
    if(pc_custom())apply(ramp);
    else ORIGINAL_PAD(am_value,ramp);
}
/* Main, after a mode flag transition and before original bulk recompute.
 * Sample the same filtered/calibrated value as the stock startup resync. */
KEEP void am_mode_changed(void) {
    uint32_t v=POT(0);am_value=v>127?127:v;
    if(!pc_custom())ORIGINAL_PAD(am_value,1);
}
KEEP void am_refresh(uint32_t ramp){apply(ramp);}
KEEP uint32_t am_query(const uint8_t *packet) {
    if(*(const uint32_t*)packet!=10)return 0;
    const uint8_t *p=packet+4;
    if(p[0]!=240 || p[1]!=82 || p[2] || p[3] || p[4]!=111 || p[5]!=12 || p[6]!=1 || p[7]>=127 || p[8] || p[9]!=247 || B8(0x80629b60u)!=2)return 0;
    uint32_t ipsr;__asm__ volatile("mrs %0,ipsr":"=r"(ipsr));if(ipsr)return 0;
    POST(3,AM_QUERY,p[7],0,0);return 1;
}
KEEP void am_reply(uint32_t token) {
    if(token>=127 || B8(0x80629b60u)!=2)return;
    const uint8_t reply[]={240,82,0,0,110,12,1,(uint8_t)token,(uint8_t)(LD(&mr_state)?0:2),(uint8_t)sa_mode(),(uint8_t)am_value,247};
    SEND(reply,sizeof(reply),2);
}
