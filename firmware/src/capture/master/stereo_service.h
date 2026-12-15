#ifndef L6_STEREO_SERVICE_H
#define L6_STEREO_SERVICE_H
#include <stdint.h>
typedef struct {uint32_t task;} MasterRef;
extern MasterRef *mr_state;
extern uint32_t mr_main_ready;
#define MR_HANDOFF_EVENT 3u
#define PANEL_RESTORE_MAGIC 0x4c364152u
#define MIX_QUERY_MAGIC 0x4c364d58u
void mix_reply(uint32_t);
#define SA_MIDI_MAGIC 0x4c36534du
int panel_recording(void);
void panel_poll(void);
void panel_restore(void);
void panel_show(uint32_t,uint32_t,uint32_t);
uint32_t sa_mode(void);
uint32_t sa_set(uint32_t);
void sa_notify(void);
void l6_event(uint32_t,uint32_t);
void sa_reply(uint32_t,uint32_t);
#endif
