/* Stereo-only support. No recorder hooks, files, anchor assignments or
 * history. The compatibility symbol mr_state gates routing and limiters. */
#include "stereo_service.h"
#include "stereo_aux.h"
#include "high_controller.h"
#include "aux_master.h"
#include "pad_controls.h"
#include "scenes.h"
#include "stock.h"
#include "../retention.h"
#define RECEIVE ((int32_t (*)(uint32_t*))0x80020691u)
#define DELAY ((void (*)(uint32_t))0x80074159u)
#define CREATE ((int32_t (*)(void (*)(void*),const char*,uint32_t,void*,uint32_t,uint32_t*))0x80076c61u)
#define SEND ((void (*)(const uint8_t*,uint32_t,uint32_t))0x80031649u)
#define SESSION B8(0x80629b60u)
KEEP MasterRef *mr_state;
static MasterRef service;
KEEP uint32_t mr_main_ready,mr_startup_status;
KEEP int panel_recording(void) {return REC_STATE==1u || RECORDER_BUSY;}
/* Protocol v1 on the dedicated Editor port, during an open Editor session.
 * Request: F0 52 00 00 6F 09 01 token op F7. op 0 mono,1 stereo,2 query.
 * Reply:   F0 52 00 00 6E 09 01 token status mode F7.
 * status 0 OK,1 busy,2 unavailable;4 unsolicited on-board state change.
 * Token 127 is reserved for unsolicited changes; clients use 0..126.
 * Stock parser has already assembled each message, including its length.
 * Malformed/other messages fall through to stock with no custom side effect. */
KEEP void sa_reply(uint32_t token,uint32_t status) {
    if(SESSION!=2)return;
    const uint8_t reply[]={0xf0,0x52,0,0,0x6e,9,1,(uint8_t)token,
        (uint8_t)status,(uint8_t)sa_mode(),0xf7};
    SEND(reply,sizeof(reply),2);
}
KEEP void sa_notify(void) {sa_reply(127,4);}
/* Unsolicited state events, kind0E/schema1. Event1 scene A/B/C=0/1/2;
 * event2 AUX Mute=0/1. Delivered after Main has applied the change. */
KEEP void l6_event(uint32_t event,uint32_t value) {
    if(SESSION!=2 || !LD(&mr_state))return;
    const uint8_t out[]={240,82,0,0,110,14,1,127,4,(uint8_t)event,(uint8_t)value,247};
    SEND(out,sizeof(out),2);
}
KEEP uint32_t sa_query(const uint8_t *packet) {
    if(cp_query(packet) || am_query(packet) || pc_query(packet))return 1;
    /* Check size before touching the payload. */
    if(*(const uint32_t*)packet!=10)return 0;
    const uint8_t *p=packet+4;
    if(p[0]!=0xf0 || p[1]!=0x52 || p[2] || p[3] || p[4]!=0x6f ||
       (p[5]!=9 && p[5]!=10) || p[6]!=1 || p[7]>=127 ||
       (p[5]==9?p[8]>2:p[8]!=0) || p[9]!=0xf7 || SESSION!=2)return 0;
    uint32_t ipsr;__asm__ volatile("mrs %0,ipsr":"=r"(ipsr));if(ipsr)return 0;
    /* Copy values into the queue; never retain the parser's packet pointer. */
    POST(MR_HANDOFF_EVENT,p[5]==9?SA_MIDI_MAGIC:MIX_QUERY_MAGIC,
         (uint32_t)p[7]|(uint32_t)p[8]<<8,0,0);
    return 1;
}
KEEP int32_t mr_main_receive(uint32_t *packet) {
    uint32_t was_muted=pc_muted();
    int32_t result=RECEIVE(packet);
    pc_handle(packet);
    sc_handle(packet);
    cp_handle(packet);
    if(!mr_main_ready)__atomic_store_n(&mr_main_ready,TICKS|1u,__ATOMIC_RELAXED);
    if(packet[0]==MR_HANDOFF_EVENT) {
        if(packet[1]==AM_QUERY && packet[2]<127)am_reply(packet[2]);
        else if(packet[1]==MIX_QUERY_MAGIC && SESSION==2 && packet[2]<127)mix_reply(packet[2]);
        else if(packet[1]==SA_TOGGLE_MAGIC && LD(&mr_state))sa_toggle();
        else if(packet[1]==SA_MIDI_MAGIC && SESSION==2 && packet[2]<=0x27eu) {
            uint32_t token=packet[2]&255u,op=packet[2]>>8;
            if(token<127 && op<=2)sa_reply(token,!LD(&mr_state)?2:op==2?0:sa_set(op));
        }
    }
    if(LD(&mr_state))panel_restore();
    if(was_muted!=pc_muted())l6_event(2,pc_muted());
    return result;
}
KEEP __attribute__((noreturn)) void mr_worker_entry(void *unused) {
    (void)unused;
    for(;;){if(LD(&mr_state))panel_poll();DELAY(25);}
}
KEEP void startup_observe(uint32_t unused,uint32_t first_result) {
    (void)unused;if(!mr_startup_status)mr_startup_status=first_result?2:1;
}
KEEP void startup_register(void) {
    if(mr_startup_status!=1)return;
    mr_startup_status=3;
    cp_init();
    /* Same 8KiB stack and low priority as upstream, with much less work. */
    if(CREATE(mr_worker_entry,"L6Stereo",2048,0,1,&service.task)!=1 || !service.task)return;
    ST(&mr_state,&service);mr_startup_status=4;
}
