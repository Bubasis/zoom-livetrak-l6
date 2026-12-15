/* Read-only snapshot of all 66 stock CC-mapped mixer controls. Main owns
 * live control changes and invokes this between events. No setters, MIDI CC
 * output, flash or filesystem calls. Values use native outgoing MIDI units.
 * Source: original L6 1.10 getters and physical/MIDI dispatchers. */
#include <stdint.h>
#include "stereo_service.h"
#include "stock.h"
#include "../retention.h"
#define GET1(a,x) ((int32_t (*)(uint32_t))((a)|1u))(x)
#define GET2(a,x,y) ((int32_t (*)(uint32_t,uint32_t))((a)|1u))(x,y)
#define SEND ((void (*)(const uint8_t*,uint32_t,uint32_t))0x80031649u)
#define SESSION B8(0x80629b60u)
/* Ordering is the stock66-entry CC assignment order; independent of which
 * CC numbers are assigned, including unassigned controls. */
KEEP uint32_t mix_values(uint8_t *out) {
    for(uint32_t channel=0;channel<6;channel++) {
        uint32_t lane=channel<2?channel:2*channel-2;
        int32_t v[10]={GET2(0x80005fa8u,lane,0),GET2(0x80005f90u,lane,1),
          GET2(0x80005fa8u,lane,1),GET2(0x80005fa8u,lane,2),
          GET2(0x80005f10u,lane,0),GET2(0x80005f10u,lane,1),
          GET2(0x80005f60u,lane,0),GET1(0x80006028u,lane),
          GET1(0x80005f40u,lane),GET1(0x80005f50u,lane)};
        for(uint32_t group=0;group<10;group++) {
            if(v[group]<0 || v[group]>(group==9?1:127))return 3;
            out[group*6+channel]=(uint8_t)(group==9?v[group]*127:v[group]);
        }
    }
    for(uint32_t k=0;k<4;k++) {
        uint32_t channel=k+2,lane=2*channel-2;
        int32_t v=GET1(0x80005fd0u,lane);
        if(v<0 || v>1)return 3;
        out[60+k]=(uint8_t)(v*127);
    }
    int32_t effect=GET1(0x800060b8u,0),comp=GET1(0x80006018u,0);
    if(effect<0 || effect>4 || comp<0 || comp>1)return 3;
    static const uint8_t effect_cc[5]={0,26,51,77,102};
    out[64]=effect_cc[effect];out[65]=(uint8_t)(comp*127);
    return 0;
}
/* Query F0 52 00 00 6F 0A 01 token 00 F7.
 * Reply F0 52 00 00 6E 0A 01 token status count [values] F7.
 * Success count66,77bytes total. Invalid stored values status3,count0.
 * All payload bytes are MIDI-safe; no arbitrary memory is exposed. */
KEEP void mix_reply(uint32_t token) {
    if(SESSION!=2 || token>=127)return;
    uint8_t reply[77];
    reply[0]=0xf0;reply[1]=0x52;reply[2]=reply[3]=0;reply[4]=0x6e;
    reply[5]=10;reply[6]=1;reply[7]=(uint8_t)token;
    uint32_t status=mix_values(reply+10);
    reply[8]=(uint8_t)status;reply[9]=status?0:66;
    uint32_t n=status?10:76;reply[n++]=0xf7;
    SEND(reply,n,2);
}
