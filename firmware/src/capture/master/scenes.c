/* Companion data shares native settings persistence; no custom flash writer.
 * Physical arming is separate from native command/MIDI recall. Main owns it. */
#include "scenes.h"
#include "stock.h"
#include "stereo_service.h"
#include "stereo_aux.h"
#include "aux_master.h"
#include "pad_controls.h"
#include "high_controller.h"
#include "../retention.h"
#define P 0x804439a0u
#define MIX_SIZE 0x306u
#define SLOT_SIZE 200u
#define RECORD(i) ((volatile uint8_t*)(CONFIG+0x415u+SLOT_SIZE*(i)))
#define KEY ((uint32_t(*)(uint32_t))0x80008479u)
#define DRAW ((void(*)(uint32_t))0x8003fda9u)
#define LOCK ((uint32_t(*)(uint32_t,uint32_t))0x80076951u)
#define UNLOCK ((uint32_t(*)(uint32_t,uint32_t,uint32_t,uint32_t))0x800763d9u)
#define LED(i) ((volatile uint8_t*)(0x8062939cu+2u*(29u+(i))))
#define VIEW B8(CONFIG+0x2310u)
extern uint8_t cp_mode[9],cp_channel[54],cp_cc[54];
extern uint32_t pc_saved;
extern uint32_t cp_crc(const volatile uint8_t*,uint32_t);
extern void sc_save_original(uint32_t);
extern int32_t sc_recall_original(uint32_t);
extern void sc_led_original(uint32_t,uint32_t,uint32_t);
KEEP uint32_t sc_armed,sc_arm_time;
static uint32_t pressed,used,erase_press;
static uint32_t word(const volatile uint8_t*p){return p[0]|(uint32_t)p[1]<<8|(uint32_t)p[2]<<16|(uint32_t)p[3]<<24;}
static void put(volatile uint8_t*p,uint32_t v){for(uint32_t i=0;i<4;i++)p[i]=(uint8_t)(v>>(i*8));}
static uint32_t half(const volatile uint8_t*p){return p[0]|(uint32_t)p[1]<<8;}
static void put_half(volatile uint8_t*p,uint32_t v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);}
static uint32_t valid_slot(uint32_t s){return s<3 && (W(CONFIG+0x308u)&(1u<<s));}
static uint32_t native_cc(uint32_t v){return !v || (v<120 && v!=32 && (v<96 || v>101));}
KEEP uint32_t sc_record_valid(const volatile uint8_t*p,uint32_t slot){
 if(slot>=3 || word(p)!=0x3153434cu || p[4]!=1 || p[5]!=slot || half(p+6)!=SLOT_SIZE || word(p+196)!=cp_crc(p,196))return 0;
 if(p[12]>1 || p[13]>15 || p[14]>1 || p[15]>1 || half(p+190)>511 || half(p+192)>511 || p[194] || p[195])return 0;
 for(uint32_t i=0;i<66;i++)if(!native_cc(p[16+i]))return 0;
 for(uint32_t i=0;i<54;i++){
  if(p[82+i]>15 || p[136+i]>127)return 0;
  for(uint32_t j=0;j<i;j++)if(p[82+i]==p[82+j] && p[136+i]==p[136+j])return 0;
 }
 return 1;
}
KEEP void sc_init(void){sc_armed=sc_arm_time=pressed=used=erase_press=0;}
static void expire(void){if(sc_armed && (int32_t)(TICKS-sc_arm_time)>=5000)sc_armed=0;}
KEEP void sc_led(uint32_t slot,uint32_t mode,uint32_t level){
 if(!LD(&mr_state)){sc_led_original(slot,mode,level);return;}
 if(slot>=3)return;expire();uint32_t l=0,b=0;
 if(valid_slot(slot)){l=slot==W(CONFIG+0x2308u)?16:2;if(sc_armed==slot+1){l=16;b=1;}}
 LOCK(W(0x80446840u),0xffffffffu);LED(slot)[0]=(uint8_t)l;LED(slot)[1]=(uint8_t)b;UNLOCK(W(0x80446840u),0,0,0);
}
KEEP void sc_refresh(void){for(uint32_t i=0;i<3;i++)sc_led(i,0,0);}
static void capture(uint32_t slot){
 volatile uint8_t*p=RECORD(slot);
 for(uint32_t i=0;i<SLOT_SIZE;i++)p[i]=0;
 put(p,0x3153434cu);p[4]=1;p[5]=(uint8_t)slot;put_half(p+6,SLOT_SIZE);
 put(p+8,cp_crc((const volatile uint8_t*)CONFIG,MIX_SIZE));
 p[12]=(uint8_t)sa_mode();p[13]=B8(CONFIG+0x328u);p[14]=B8(CONFIG+0x31eu);p[15]=B8(CONFIG+0x31fu);
 for(uint32_t i=0;i<66;i++)p[16+i]=B8(CONFIG+0x32du+i);
 uint32_t active=0;for(uint32_t i=0;i<9;i++)if(cp_mode[i])active|=1u<<i;
 for(uint32_t i=0;i<54;i++){p[82+i]=cp_channel[i];p[136+i]=cp_cc[i];}
 put_half(p+190,active);put_half(p+192,pc_saved);put(p+196,cp_crc(p,196));
}
KEEP void sc_save(uint32_t slot){
 if(slot>=3)return;
 if(!LD(&mr_state)){sc_save_original(slot);return;}
 sc_armed=0;capture(slot);sc_save_original(slot);
 /* Physical releases are consumed by this module, not the native latch. */
 B8(0x801f8bf1u+slot)=0;SAVE();sc_refresh();
}
static void apply(const volatile uint8_t*p){
 AUX_MODE[0]=p[12]?165:0;AUX_MODE[1]=p[12]?90:0;
 ((void(*)(uint32_t))0x800065e1u)(p[13]);
 ((void(*)(uint32_t))0x80006591u)(p[14]);
 ((void(*)(uint32_t))0x800065f1u)(p[15]);
 for(uint32_t i=0;i<66;i++)((void(*)(uint32_t,uint32_t))0x800065d1u)(i,p[16+i]);
 for(uint32_t i=0;i<54;i++){cp_channel[i]=p[82+i];cp_cc[i]=p[136+i];}
 uint32_t a=half(p+190);for(uint32_t i=0;i<9;i++)cp_mode[i]=(uint8_t)((a>>i)&1u);
 pc_saved=half(p+192);cp_store_assignments();
}
KEEP int32_t sc_recall(uint32_t slot){
 if(!LD(&mr_state))return sc_recall_original(slot);
 if(!valid_slot(slot))return -1;
 sc_armed=0;const volatile uint8_t*p=RECORD(slot);
 if(sc_record_valid(p,slot) && word(p+8)==cp_crc((const volatile uint8_t*)(P+slot*MIX_SIZE),MIX_SIZE))apply(p);
 int32_t result=sc_recall_original(slot);
 /* Neither pad mode nor House Mute is assigned anywhere in this path. */
 am_refresh(1);if(VIEW<9){DRAW(VIEW);((void(*)(uint32_t,uint32_t))0x800075d9u)(VIEW,1);}
 pc_refresh();SAVE();sc_refresh();if(result>=0)l6_event(1,slot);return result;
}
static void erase(uint32_t slot){
 if(!valid_slot(slot))return;
 sc_armed=0;((void(*)(uint32_t))0x80006949u)(W(CONFIG+0x308u)&~(1u<<slot));
 volatile uint8_t*p=RECORD(slot);for(uint32_t i=0;i<SLOT_SIZE;i++)p[i]=0;
 B8(0x801f8bf1u+slot)=0;SAVE();sc_refresh();
}
KEEP void sc_handle(uint32_t*p){
 if(!LD(&mr_state))return;
 if(p[0]==3 && p[1]==PC_TICK){if(sc_armed){expire();sc_refresh();}return;}
 if(p[0]!=0 || p[2]<27 || p[2]>29)return;
 uint32_t slot=p[2]-27,bit=1u<<slot,sub=p[1];expire();
 if(sub==0 || sub==8){pressed|=bit;used&=~bit;
  if(pc_custom() && KEY(21)==1){erase_press|=bit;sc_armed=0;}
  else{erase_press&=~bit;if(sc_armed && sc_armed!=slot+1)sc_armed=0;}
 }
 else if(sub==3){ /* stock one-second hold event, mapped to native event4 */
  if((pressed&bit) && !(used&bit) && !(erase_press&bit)){used|=bit;sc_save(slot);}
 }
 else if(sub==1 || sub==9){
  if(pressed&bit){
   pressed&=~bit;
   if(erase_press&bit){if(pc_custom() && KEY(21)==1)erase(slot);}
   else if(!(used&bit) && valid_slot(slot)){
    if(sc_armed==slot+1)sc_recall(slot);else{sc_armed=slot+1;sc_arm_time=TICKS;}
   }
  }
  used&=~bit;erase_press&=~bit;B8(0x801f8bf1u+slot)=0;
 }
 p[0]=3;p[1]=0;sc_refresh();
}
