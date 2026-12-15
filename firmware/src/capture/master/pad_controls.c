/* Main owns modes, gestures and LEDs. Worker only posts a coalesced wake. */
#include "pad_controls.h"
#include "high_controller.h"
#include "stereo_service.h"
#include "stereo_aux.h"
#include "aux_master.h"
#include "stock.h"
#include "scenes.h"
#include "../retention.h"
#define VIEW B8(CONFIG+0x2310u)
#define KEY ((uint32_t (*)(uint32_t))0x800085a9u)
#define DRAW ((void (*)(uint32_t))0x800412f9u)
#define GET_POINT ((uint32_t (*)(uint32_t,uint32_t))0x80005f89u)
#define SET_POINT ((void (*)(uint32_t,uint32_t,uint32_t))0x8003efa1u)
#define LOCK ((uint32_t (*)(uint32_t,uint32_t))0x80078011u)
#define UNLOCK ((uint32_t (*)(uint32_t,uint32_t,uint32_t,uint32_t))0x80077a99u)
#define SEND ((void (*)(const uint8_t*,uint32_t,uint32_t))0x80031b71u)
#define LED(n) ((volatile uint8_t*)(0x8051639cu+2u*(n)))
#define STORE ((volatile uint8_t*)(CONFIG+0x391u+120u))
#define REPLAY 0x4c365052u
extern uint8_t cp_mode[9];
extern uint32_t cp_crc(const volatile uint8_t*,uint32_t);
extern void pc_pad_original(uint32_t,uint32_t,uint32_t);
extern void pc_mute_original(uint32_t,uint32_t);
KEEP uint32_t pc_native,pc_house,pc_edit,pc_aux,pc_saved,pc_loaded;
static uint32_t down,cancel,chord,started,last_tick,confirm_until,pending,sent,pressed_at[4];
static uint32_t tick_posted,nested;
KEEP uint32_t pc_reset_armed;
static uint32_t fx_seen,settings_dirty,fx_old[3];
static uint8_t native_led[8];
static void fx_turn(uint32_t,int32_t);
static void fx_follow(void);
static const uint8_t lanes[]={0,1,2,4,6,8};
static uint32_t word(const volatile uint8_t*p){return p[0]|(uint32_t)p[1]<<8|(uint32_t)p[2]<<16|(uint32_t)p[3]<<24;}
static void put(volatile uint8_t*p,uint32_t v){for(uint32_t i=0;i<4;i++)p[i]=(uint8_t)(v>>(8*i));}
KEEP uint32_t pc_record_valid(const volatile uint8_t*p){return word(p)==0x3150444cu && p[4]<=1 && p[5]==(uint8_t)(p[4]^255u) && !p[6] && !p[7] && word(p+8)==cp_crc(p,8);}
KEEP uint32_t pc_custom(void){return !pc_native && !!LD(&mr_state);}
KEEP uint32_t pc_muted(void){return pc_house;}
KEEP uint32_t pc_overlay(void){return pc_edit;}
KEEP uint32_t pc_point(uint32_t ch){return ch<6?GET_POINT(lanes[ch],pc_aux):0;}
KEEP void pc_init(void){sc_init();pc_native=pc_house=pc_edit=pc_aux=pc_saved=pc_loaded=0;down=cancel=chord=pending=sent=confirm_until=nested=pc_reset_armed=fx_seen=settings_dirty=0;}
static void load(void){if(pc_loaded || !LD(&mr_state))return;pc_native=pc_record_valid(STORE)?STORE[4]:0;pc_loaded=1;am_mode_changed();am_refresh(1);}
static uint32_t active(void){uint32_t mask=0;for(uint32_t i=0;i<9;i++)if(cp_mode[i])mask|=1u<<i;return mask;}
static void page_set(uint32_t mask){for(uint32_t i=0;i<9;i++)cp_mode[i]=(uint8_t)((mask>>i)&1);if(VIEW<9){DRAW(VIEW);((void(*)(uint32_t,uint32_t))0x80007669u)(VIEW,1);}}
/* A page hold while suspended starts a new set; subsequent holds edit it. */
KEEP void pc_page_changed(void){pc_saved=active();}
static void write_led(uint32_t n,uint32_t level,uint32_t blink){LED(n)[0]=(uint8_t)level;LED(n)[1]=(uint8_t)blink;}
KEEP void pc_refresh(void){
 if(!LD(&mr_state) || !pc_loaded)return;
 LOCK(W(0x80333840u),0xffffffffu);
 if(confirm_until && (int32_t)(confirm_until-TICKS)>0){for(uint32_t i=0;i<4;i++)write_led(44+i,16,1);}
 else if(pc_custom()){
  if(pc_edit==2){
   write_led(44,16,0);write_led(45,16,!B8(CONFIG+0x31eu));
   write_led(46,16,B8(CONFIG+0x31fu)==1);write_led(47,pc_reset_armed?16:0,pc_reset_armed);
  }else{write_led(44,0,0);write_led(45,pc_edit==1?16:0,0);
   write_led(46,active()?16:2,!!active());write_led(47,16,pc_house);}

 }else for(uint32_t i=0;i<4;i++)write_led(44+i,native_led[2*i],native_led[2*i+1]);
 if(pc_custom() || pc_house)for(uint32_t i=0;i<6;i++){
  uint32_t mute=B8(CONFIG+21u*lanes[i])==1;
  write_led(i,(mute || pc_house)?16:0,pc_house && !mute);
 }
 if(pc_edit==1)for(uint32_t i=0;i<9;i++)write_led(12+i, i==4+pc_aux?16:0,0);
 UNLOCK(W(0x80333840u),0,0,0);
}
KEEP void pc_mute_led(uint32_t ch,uint32_t on){pc_mute_original(ch,on);if(ch<6 && pc_house){LOCK(W(0x80333840u),0xffffffffu);write_led(ch,16,on==1?0:1);UNLOCK(W(0x80333840u),0,0,0);}}
KEEP void pc_pad_led(uint32_t pad,uint32_t mode,uint32_t level){
 pc_pad_original(pad,mode,level);
 if(pad<4){native_led[2*pad]=LED(44+pad)[0];native_led[2*pad+1]=LED(44+pad)[1];if(pc_custom() && pc_loaded)pc_refresh();}
}
static void edit_end(void){if(!pc_edit)return;if(pc_edit==2 && settings_dirty){settings_dirty=0;SAVE();}pc_edit=0;pc_reset_armed=0;fx_seen=0;if(VIEW<9){DRAW(VIEW);for(uint32_t i=0;i<9;i++)((void(*)(uint32_t,uint32_t))0x80007669u)(i,i==VIEW);} }
static uint32_t set_native(uint32_t native){
 if(native>1)return 3;if(panel_recording())return 1;
 if(native==pc_native)return 0;
 edit_end();for(uint32_t i=0;i<4;i++)((void(*)(uint32_t))0x80002d99u)(i);pc_house=0;pc_refresh();pc_native=native;pending=sent=nested=0;cancel=1;
 put(STORE,0x3150444cu);STORE[4]=(uint8_t)native;STORE[5]=(uint8_t)(native^255u);STORE[6]=STORE[7]=0;put(STORE+8,cp_crc(STORE,8));SAVE();
 am_mode_changed();am_refresh(1);confirm_until=TICKS+1000;pc_refresh();return 0;
}
/* Native parameter ranges are internal units: percentages0..100 and delay
 * time9..1999, displayed by the editor as10..2000ms. */
#define FX_TYPE ((uint32_t(*)(uint32_t))0x80006149u)
#define FX_VALUE ((int32_t(*)(uint32_t,uint32_t,uint32_t))0x80006129u)
#define FX_RANGE ((int32_t(*)(uint32_t,uint32_t,uint32_t))0x80005eb1u)
#define FX_SET ((void(*)(uint32_t,uint32_t,int32_t))0x8003f571u)
extern void cp_ring_original(uint32_t,uint32_t,uint32_t);
static uint32_t effect(void){uint32_t f=FX_TYPE(0);return f<5?f:0;}
KEEP void pc_ring_overlay(uint32_t ch){
 if(ch>=6)return;
 if(pc_edit==1){uint32_t end=pc_point(ch)?8:0;LOCK(W(0x80333840u),0xffffffffu);
  for(uint32_t i=0;i<9;i++)write_led(48+9*ch+i,i==end?16:0,0);
  UNLOCK(W(0x80333840u),0,0,0);return;}
 if(pc_edit!=2)return;
 if(ch<2){uint32_t f=effect();int32_t lo=FX_RANGE(f,ch,1),hi=FX_RANGE(f,ch,2),v=FX_VALUE(f,ch,0);
  if(v<lo)v=lo;if(v>hi)v=hi;uint32_t norm=hi>lo?(uint32_t)(v-lo)*127u/(uint32_t)(hi-lo):0;
  cp_ring_original(ch,0,((const uint8_t*)0x800a2a38u)[norm]);
 }else if(ch>=4){
  uint32_t norm=cp_knob_setting(ch)*127u/112u;
  cp_ring_original(ch,0,((const uint8_t*)0x800a2a38u)[norm]);
 }else{LOCK(W(0x80333840u),0xffffffffu);for(uint32_t i=0;i<9;i++)write_led(48+9*ch+i,0,0);UNLOCK(W(0x80333840u),0,0,0);}
}
static void fx_turn(uint32_t param,int32_t delta){
 uint32_t f=effect();int32_t old=FX_VALUE(f,param,0),v=old+delta,lo=FX_RANGE(f,param,1),hi=FX_RANGE(f,param,2);
 if(v<lo)v=lo;if(v>hi)v=hi;if(v!=old){FX_SET(f,param,v);settings_dirty=1;}
}
static void fx_follow(void){
 uint32_t f=effect(),a=(uint32_t)FX_VALUE(f,0,0),b=(uint32_t)FX_VALUE(f,1,0);
 if(!fx_seen || f!=fx_old[0] || a!=fx_old[1] || b!=fx_old[2]){
  fx_seen=1;fx_old[0]=f;fx_old[1]=a;fx_old[2]=b;if(VIEW<9)DRAW(VIEW);
 }
}
KEEP void pc_reset(void){
 pc_reset_armed=0;if(panel_recording())return;settings_dirty=0;
 /* Initialize only the native mixer record, never global scenes, pad state,
  * file assignments or physical shared-knob positions. Apply captured FX. */
 ((void(*)(void*))0x800324e9u)((void*)CONFIG);
 static const uint16_t fx[5][2]={{40,50},{50,50},{90,30},{504,35},{504,50}};
 for(uint32_t f=0;f<5;f++)for(uint32_t k=0;k<2;k++)FX_SET(f,k,fx[f][k]);
 ((void(*)(uint32_t))0x80006611u)(0); /* battery Alkaline */
 ((void(*)(uint32_t))0x800065a9u)(1); /* auto power10h */
 ((void(*)(uint32_t))0x80006621u)(0); /* MIDI control enabled */
 ((void(*)(uint32_t))0x800069c9u)(0); /* recorder multitrack */
 ((void(*)(uint32_t))0x80006681u)(0); /* MIDI Out */
 ((void(*)(uint32_t))0x80006671u)(0); /* MIDI channel1 */
 static const uint8_t cc[66]={1,2,3,4,5,6,11,12,13,14,15,16,21,22,23,24,25,26,33,34,35,36,37,38,43,44,45,46,47,48,53,54,55,56,57,58,63,64,65,66,67,68,73,74,75,76,77,78,83,84,85,86,87,88,93,94,95,102,103,104,109,110,113,114,117,119};
 for(uint32_t i=0;i<66;i++)((void(*)(uint32_t,uint32_t))0x80006661u)(i,cc[i]);
 AUX_MODE[0]=AUX_MODE[1]=0;pc_house=pc_native=pc_saved=0;cp_defaults();
 put(STORE,0x3150444cu);STORE[4]=0;STORE[5]=255;STORE[6]=STORE[7]=0;put(STORE+8,cp_crc(STORE,8));
 ((void(*)(uint32_t))0x8003d601u)(1); /* native audio/controls reapply */
 am_mode_changed();am_refresh(1);SAVE();fx_seen=0;if(VIEW<9)DRAW(VIEW);pc_refresh();
}

static void replay(uint32_t pad,uint32_t subtype){POST(0,subtype,21+pad,0,REPLAY);}
static void mask_step(uint32_t mask,uint32_t now){
 if(mask==15){if(!chord){chord=1;started=now;}cancel=1;pending=0;edit_end();if(now-started>=2000 && chord==1){chord=2;set_native(!pc_native);}}
 else if(chord==1){chord=0;started=0;}
 if(!mask && !down){cancel=chord=0;}
}
static void tick(void){
 uint32_t mask=0;for(uint32_t i=0;i<4;i++)if(KEY(21+i)==1)mask|=1u<<i;
 mask_step(mask,TICKS);
 if(pc_native && !cancel)for(uint32_t i=0;i<4;i++)if((pending&(1u<<i)) && TICKS-pressed_at[i]>=120){pending&=~(1u<<i);sent|=1u<<i;replay(i,0);}
 if(!mask && pc_edit)edit_end();
 if(pc_edit==2)fx_follow();
 pc_refresh();
}
KEEP void pc_poll(void){
 if(!LD(&mr_state))return;
 /* Fixed25ms service wake, Main performs all work; no writes from worker. */
 if(TICKS-last_tick>=25 && !__atomic_load_n(&tick_posted,__ATOMIC_RELAXED)){last_tick=TICKS;__atomic_store_n(&tick_posted,1,__ATOMIC_RELAXED);POST(3,PC_TICK,0,0,0);}
}
static void reply(uint32_t token,uint32_t status){
 if(B8(0x80516b60u)!=2)return;
 uint32_t mask=active();
 const uint8_t out[]={240,82,0,0,110,13,1,(uint8_t)token,(uint8_t)status,(uint8_t)pc_native,(uint8_t)pc_house,(uint8_t)(mask&127),(uint8_t)(mask>>7),(uint8_t)(pc_saved&127),(uint8_t)(pc_saved>>7),247};SEND(out,sizeof(out),2);
}
/* Kind0F/schema1: query or replace remembered selection. Preserve whether
 * any controller pages are active; do not alter knob values or save flash. */
static void selection_reply(uint32_t token,uint32_t status){
 if(B8(0x80516b60u)!=2)return;
 uint32_t a=active();
 const uint8_t out[]={240,82,0,0,110,15,1,(uint8_t)token,(uint8_t)status,
  (uint8_t)(a&127),(uint8_t)(a>>7),(uint8_t)(pc_saved&127),(uint8_t)(pc_saved>>7),247};
 SEND(out,sizeof(out),2);
}
static uint32_t selection_query(const uint8_t*packet){
 uint32_t len=*(const uint32_t*)packet;if(len!=10 && len!=12)return 0;
 const uint8_t*p=packet+4;
 if(p[0]!=240 || p[1]!=82 || p[2] || p[3] || p[4]!=111 || p[5]!=15 || p[6]!=1 || p[7]>=127 || p[len-1]!=247 || B8(0x80516b60u)!=2)return 0;
 uint32_t op=p[8],mask=0;
 if(op==0){if(len!=10)return 0;}
 else if(op==1){if(len!=12 || p[9]>127 || p[10]>3)return 0;mask=p[9]|(uint32_t)p[10]<<7;}
 else return 0;
 uint32_t ipsr;__asm__ volatile("mrs %0,ipsr":"=r"(ipsr));if(ipsr)return 0;
 POST(3,PC_SELECTION,p[7]|op<<8,mask,0);return 1;
}
KEEP uint32_t pc_query(const uint8_t*packet){
 if(selection_query(packet))return 1;
 if(*(const uint32_t*)packet!=10)return 0;const uint8_t*p=packet+4;
 if(p[0]!=240 || p[1]!=82 || p[2] || p[3] || p[4]!=111 || p[5]!=13 || p[6]!=1 || p[7]>=127 || p[8]>2 || p[9]!=247 || B8(0x80516b60u)!=2)return 0;
 uint32_t ipsr;__asm__ volatile("mrs %0,ipsr":"=r"(ipsr));if(ipsr)return 0;
 POST(3,PC_QUERY,p[7]|(uint32_t)p[8]<<8,0,0);return 1;
}
KEEP void pc_handle(uint32_t*p){
 load();if(!LD(&mr_state))return;
 if(p[0]==3 && p[1]==PC_SELECTION){
  uint32_t token=p[2]&255,op=p[2]>>8,mask=p[3];
  if(token>=127 || op>1 || mask>511 || B8(0x80516b60u)!=2)return;
  if(op==1){uint32_t a=active();pc_saved=mask;if(a)page_set(mask);pc_refresh();}
  selection_reply(token,0);return;
 }
 if(p[0]==3){if(p[1]==PC_TICK){__atomic_store_n(&tick_posted,0,__ATOMIC_RELAXED);tick();}else if(p[1]==PC_QUERY){uint32_t token=p[2]&255,op=p[2]>>8;if(token<127 && op<=2)reply(token,op==2?0:set_native(op));}return;}
 if(p[0]!=0)return;
 if(p[4]==REPLAY){p[4]=0;return;}
 uint32_t id=p[2],sub=p[1];
 if(id>=21 && id<25){
  uint32_t i=id-21,bit=1u<<i;
  if(sub==0){
   down|=bit;pressed_at[i]=TICKS;
   if(pc_native)pending|=bit;
   else if(pc_edit==2 && i>0)nested|=bit;
   else if(i==0){edit_end();pc_edit=2;fx_seen=0;pc_reset_armed=0;if(VIEW<9)DRAW(VIEW);}
   else if(i==1){pc_edit=1;pc_aux=0;if(VIEW<9)DRAW(VIEW);}
  }
  else if(sub==1){
   down&=~bit;
   if(pc_native){if(!cancel){if(pending&bit){pending&=~bit;replay(i,0);}if((sent|pending)&bit || !cancel)replay(i,1);}sent&=~bit;}
   else if(nested&bit){
    nested&=~bit;
    if(!cancel && pc_edit==2){
     if(i==1){((void(*)(uint32_t))0x80006621u)(!B8(CONFIG+0x31eu));SAVE();}
     else if(i==2){((void(*)(uint32_t))0x80006681u)(!B8(CONFIG+0x31fu));SAVE();}
     else if(i==3){if(pc_reset_armed)pc_reset();else pc_reset_armed=1;}
    }
   }
   else if(!cancel){if(i==0 || i==1)edit_end();else if(i==2){uint32_t a=active();if(a){pc_saved=a;page_set(0);}else if(pc_saved)page_set(pc_saved);}else{pc_house=!pc_house;am_refresh(1);}}
  }
  if(pc_native && sub>1 && !cancel && !(pending&bit))return;
  mask_step(down,TICKS);p[0]=3;p[1]=0;pc_refresh();return;
 }
 if(pc_edit){
  if(id>=12 && id<=20){if(pc_edit==1 && sub==0 && (id==16 || id==17)){pc_aux=id-16;if(VIEW<9)DRAW(VIEW);}p[0]=3;p[1]=0;pc_refresh();return;}
  if(id>=35 && id<41){int32_t delta=(int8_t)p[3];uint32_t ch=id-35;
   if(pc_edit==2){if(ch<2 && delta)fx_turn(ch,delta);else if(ch>=4 && cp_knob_edit(ch,delta))settings_dirty=1;}
   else if(delta && pc_point(ch)!=(uint32_t)(delta>0)){SET_POINT(ch,pc_aux,delta>0);SAVE();}
   if(VIEW<9)DRAW(VIEW);p[0]=3;p[1]=0;return;}
 }
}
