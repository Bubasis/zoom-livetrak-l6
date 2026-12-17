/* Nine independent controller pages. Assignment persistence uses a CRC-tagged
 * record in stock global reserved bytes; only the native save task writes flash.
 * Modes and controller values are never persisted. Main owns mutable state. */
#include <stdint.h>
#include "stereo_service.h"
#include "high_controller.h"
#include "pad_controls.h"
#include "stereo_aux.h"
#include "scenes.h"
#include "stock.h"
#include "../retention.h"
#define VIEW B8(0x803300d8u)
#define SESSION B8(0x80516b60u)
#define KEY ((uint32_t (*)(uint32_t))0x800085a9u)
#define DRAW ((void (*)(uint32_t))0x800412f9u)
#define SEND ((void (*)(const uint8_t*,uint32_t,uint32_t))0x80031b71u)
#define LOCK ((uint32_t (*)(uint32_t,uint32_t))0x80078011u)
#define UNLOCK ((uint32_t (*)(uint32_t,uint32_t,uint32_t,uint32_t))0x80077a99u)
#define LED_LOCK W(0x80333840u)
#define LED(n) ((volatile uint8_t *)(0x8051639cu+2u*((n)+12u)))
#define PAGES 9u
#define KNOBS 54u
#define STORE ((volatile uint8_t *)(CONFIG+0x391u))
#define STORE_SIZE 120u
extern void cp_draw_original(uint32_t);
KEEP uint32_t cp_render_page; /* page+1 during a native full redraw,0 otherwise */
extern void cp_ring_original(uint32_t,uint32_t,uint32_t);
KEEP uint8_t cp_mode[9],cp_cc[54],cp_channel[54],cp_value[54];
static uint32_t loaded;
static uint32_t held,seen,holding,fired,up,hold_page;
static int available(void) {return !!LD(&mr_state);}
KEEP uint32_t cp_crc(const volatile uint8_t *p,uint32_t n) {
    uint32_t c=0xffffffffu;
    for(uint32_t i=0;i<n;i++){c^=p[i];for(uint32_t k=0;k<8;k++)c=(c>>1)^((0u-(c&1u))&0xedb88320u);}
    return ~c;
}
static uint32_t get32(const volatile uint8_t *p) {return p[0]|(uint32_t)p[1]<<8|(uint32_t)p[2]<<16|(uint32_t)p[3]<<24;}
static void put32(volatile uint8_t *p,uint32_t v) {for(uint32_t k=0;k<4;k++)p[k]=(uint8_t)(v>>(8*k));}
KEEP uint32_t cp_record_valid(const volatile uint8_t *p) {
    if(get32(p)!=0x4143364cu || p[4]!=1 || p[5]!=54 || p[6] || p[7] || cp_crc(p,116)!=get32(p+116))return 0;
    for(uint32_t i=0;i<54;i++) {
        if(p[8+i]>15 || p[62+i]>127)return 0;
        for(uint32_t j=0;j<i;j++)if(p[8+i]==p[8+j] && p[62+i]==p[62+j])return 0;
    }
    return 1;
}
/* 120 assignment + 12 pad + 3*200 scene bytes precede L6KN.
 * CONFIG+0x66d..0x678 is inside the stock +0x391..0x78f clear. */
#define KNOB_OFFSET 732u
#define KNOB_EVENT 0x4c364b4eu
#define FAST_MS 15u
#define SLOW_MS 120u
static uint8_t sensitivity,ramp;
static uint32_t last_tick[KNOBS];
static int8_t remainder16[KNOBS];
static uint8_t timed[KNOBS];

static int knob_valid(const volatile uint8_t *p) {
    return get32(p)==0x4e4b364cu && p[4]==1 && p[5]>=16 && p[5]<=128 &&
           p[6]<=112 && !p[7] && get32(p+8)==cp_crc(p,8);
}
static void knob_init(void) {
    sensitivity=16;ramp=0;
    for(uint32_t i=0;i<KNOBS;i++){timed[i]=0;remainder16[i]=0;}
}
static void knob_store(void) {
    volatile uint8_t *p=STORE+KNOB_OFFSET;
    put32(p,0x4e4b364cu);p[4]=1;p[5]=sensitivity;p[6]=ramp;p[7]=0;
    put32(p+8,cp_crc(p,8));
}
/* Panel edits and Editor sets share the record but request saves separately. */
static uint32_t knob_set(uint32_t s,uint32_t r) {
    if(sensitivity==s && ramp==r)return 0;
    sensitivity=s;ramp=r;knob_store();
    for(uint32_t i=0;i<KNOBS;i++)remainder16[i]=0;
    return 1;
}
static void load(void);
uint32_t cp_knob_setting(uint32_t ch) {
    load();return ch==5?sensitivity-16u:ramp;
}
uint32_t cp_knob_edit(uint32_t ch,int32_t delta) {
    int32_t v=(int32_t)cp_knob_setting(ch)+delta;
    if(v<0)v=0;if(v>112)v=112;
    return ch==5?knob_set(v+16,ramp):knob_set(sensitivity,v);
}
/* PANEL batches signed counts. Interpolate the extra gain from ramp/16
 * to zero, rounding once to a sixteenth. Unsigned elapsed handles wrap. */
static int32_t knob_step(uint32_t i,int32_t d) {
    if(!d)return 0;
    uint32_t now=TICKS,dt=now-last_tick[i];
    if(!timed[i])dt=SLOW_MS;
    timed[i]=1;last_tick[i]=now;
    if(sensitivity==16 && !ramp)return d;
    uint32_t step=(uint32_t)(d<0?-d:d)*sensitivity;
    if(ramp && dt<SLOW_MS) {
        if(dt<FAST_MS)dt=FAST_MS;
        const uint32_t denom=16*(SLOW_MS-FAST_MS);
        step+=(step*ramp*(SLOW_MS-dt)+denom/2)/denom;
    }
    if(step>32*16)step=32*16;
    int32_t rem=remainder16[i];
    if((rem<0)!=(d<0))rem=0;
    int32_t total=rem+(d<0?-(int32_t)step:(int32_t)step);
    remainder16[i]=total%16;
    return total/16;
}
/* Replaces only the stock reserved-byte clear at 0x8002bd82. It remains a
 * clear for every unknown/corrupt record. Valid owned bytes survive; the
 * rest of the original1023-byte reserved region is always cleared. */
KEEP void cp_reserved_clear(uint8_t *p,uint32_t value,uint32_t size) {
    uint32_t owned=size==0x3ffu && !value;
    uint32_t a=owned && cp_record_valid(p),b=owned && pc_record_valid(p+STORE_SIZE),mask=0;
    uint32_t knobs=owned && knob_valid(p+KNOB_OFFSET);
    if(owned)for(uint32_t s=0;s<3;s++)if(sc_record_valid(p+132+200*s,s))mask|=1u<<s;
    for(uint32_t i=0;i<size;i++){
        if(knobs && i>=KNOB_OFFSET && i<KNOB_OFFSET+12)continue;
        uint32_t extra=i>=132 && i<KNOB_OFFSET && (mask&(1u<<((i-132)/200)));
        if(!(a && i<STORE_SIZE) && !(b && i>=STORE_SIZE && i<STORE_SIZE+12) && !extra)p[i]=(uint8_t)value;
    }
}
static const uint8_t default_cc[54]={
    20,21,22,23,24,25, 26,27,28,29,30,31, 33,34,35,36,37,39,
    40,41,42,43,44,45, 46,47,48,49,50,51, 52,53,54,55,56,57,
    58,59,60,61,62,63, 85,86,87,88,89,90, 107,108,109,110,111,112
};
static uint32_t migrate(volatile uint8_t *p,uint32_t offset,uint32_t size) {
    volatile uint8_t *pairs=p+offset;
    for(uint32_t i=0;i<54;i++)if(pairs[i]!=15 || pairs[54+i]!=20+i)return 0;
    for(uint32_t i=0;i<54;i++)pairs[54+i]=default_cc[i];
    put32(p+size,cp_crc(p,size));
    return 1;
}
KEEP void cp_init(void) {
    loaded=0;holding=fired=up=0;knob_init();pc_init();
    for(uint32_t i=0;i<9;i++)cp_mode[i]=0;
    for(uint32_t i=0;i<54;i++){cp_cc[i]=default_cc[i];cp_channel[i]=15;cp_value[i]=0;}
}
static void load(void) {
    if(loaded || !available())return;
    /* First Main receive occurs after stock configuration load/validation. */
    uint32_t changed=0;
    for(uint32_t slot=0;slot<3;slot++){
        volatile uint8_t *p=STORE+132+200*slot;
        if(sc_record_valid(p,slot))changed|=migrate(p,82,196);
    }
    if(cp_record_valid(STORE)){
        changed|=migrate(STORE,8,116);
        for(uint32_t i=0;i<54;i++){cp_channel[i]=STORE[8+i];cp_cc[i]=STORE[62+i];}
    }
    if(knob_valid(STORE+KNOB_OFFSET)){sensitivity=STORE[KNOB_OFFSET+5];ramp=STORE[KNOB_OFFSET+6];}
    loaded=1;
    if(changed)SAVE();
}
KEEP void cp_store_assignments(void) {
    /* Publish a complete record before asking the original settings task to
     * copy/write it. CRC is last. No custom erase/program routine. */
    put32(STORE,0x4143364cu);STORE[4]=1;STORE[5]=54;STORE[6]=STORE[7]=0;
    for(uint32_t i=0;i<54;i++){STORE[8+i]=cp_channel[i];STORE[62+i]=cp_cc[i];}
    put32(STORE+116,cp_crc(STORE,116));
}
static void persist(void){cp_store_assignments();SAVE();}
KEEP void cp_defaults(void) {
    holding=fired=up=0;loaded=1;knob_init();knob_store();
    for(uint32_t i=0;i<9;i++)cp_mode[i]=0;
    for(uint32_t i=0;i<54;i++){cp_channel[i]=15;cp_cc[i]=default_cc[i];cp_value[i]=0;}
    persist();
}
KEEP void cp_select(uint32_t sel,uint32_t on) {
    if(sel>=9 || pc_overlay())return;
    uint32_t level=on==1?16:0,blink=on==1 && cp_mode[sel] && available();
    if(on==1 && sa_mode() && (sel==4 || sel==5)){level=2;}
    LOCK(LED_LOCK,0xffffffffu);LED(sel)[0]=(uint8_t)level;
    LED(sel)[1]=(uint8_t)blink;UNLOCK(LED_LOCK,0,0,0);
}
KEEP void cp_ring(uint32_t channel,uint32_t style,uint32_t pattern) {
    uint32_t page=cp_render_page?cp_render_page-1:VIEW;
    if(channel<6 && pc_overlay()){pc_ring_overlay(channel);return;}
    if(channel<6 && page<9 && cp_mode[page] && available()) {
        style=0;pattern=((const uint8_t*)0x800a2a38u)[cp_value[6*page+channel]];
    }
    cp_ring_original(channel,style,pattern);
}
/* Native page selection draws the destination before storing VIEW. Carry
 * its explicit argument through every ring write rather than reading the
 * still-old selected page. Preserve a prior context for nested redraws. */
KEEP void cp_draw(uint32_t page) {
    if(page>=9)return;
    uint32_t previous=cp_render_page;cp_render_page=page+1;
    cp_draw_original(page);cp_render_page=previous;
}
static void redraw(uint32_t page) {if(page<9 && VIEW==page){DRAW(page);cp_select(page,1);}}
static uint32_t set_mode(uint32_t page,uint32_t mode) {
    if(!available())return 2;
    if(page>=9 || mode>1)return 3;
    if(mode!=cp_mode[page]){cp_mode[page]=(uint8_t)mode;pc_page_changed();redraw(page);}
    return 0;
}
static int collision(uint32_t channel,uint32_t cc) {
    if(channel!=((uint32_t (*)(void))0x80005f69u)())return 0;
    for(uint32_t k=0;k<66;k++)if(((uint32_t (*)(uint32_t))0x80005f49u)(k)==cc)return 1;
    return 0;
}
/* Schema2. A page reply is30bytes: common header, status,page,mode, then
 * sixchannels,sixCCs,sixvalues,F7. Page127 requests an all-page reply,
 * 182bytes: status,127,nine modes,54channels,54CCs,54values,F7, or
 * 65bytes for all values only (op3). */
static void reply(uint32_t token,uint32_t status,uint32_t page,uint32_t op) {
    if(SESSION!=2)return;
    uint8_t out[182]={0xf0,0x52,0,0,0x6e,11,2,(uint8_t)token,(uint8_t)status,(uint8_t)page};
    uint32_t n=10;
    if(page==127) {
        if(op==3){for(uint32_t i=0;i<54;i++)out[n++]=cp_value[i];}
        else {
            for(uint32_t i=0;i<9;i++)out[n++]=cp_mode[i];
            for(uint32_t i=0;i<54;i++)out[n++]=cp_channel[i];
            for(uint32_t i=0;i<54;i++)out[n++]=cp_cc[i];
            for(uint32_t i=0;i<54;i++)out[n++]=cp_value[i];
        }
    } else if(page<9) {
        out[n++]=cp_mode[page];
        for(uint32_t i=0;i<6;i++)out[n++]=cp_channel[6*page+i];
        for(uint32_t i=0;i<6;i++)out[n++]=cp_cc[6*page+i];
        for(uint32_t i=0;i<6;i++)out[n++]=cp_value[6*page+i];
    }
    out[n++]=0xf7;SEND(out,n,2);
}
KEEP uint32_t cp_query(const uint8_t *packet) {
    uint32_t len=*(const uint32_t*)packet;
    if(len!=10 && len!=11 && len!=12 && len!=14)return 0;
    const uint8_t *p=packet+4;
    if(p[0]!=240 || p[1]!=82 || p[2] || p[3] || p[4]!=111 || p[7]>=127 || p[len-1]!=247 || SESSION!=2)return 0;
    if(p[5]==16 && p[6]==1) {
        if(!((len==10 && !p[8]) || (len==12 && p[8]==1)))return 0;
        uint32_t ipsr;__asm__ volatile("mrs %0,ipsr":"=r"(ipsr));if(ipsr)return 0;
        POST(3,KNOB_EVENT,p[7]|(uint32_t)p[8]<<8,p[8]?p[9]|(uint32_t)p[10]<<8:0,0);
        return 1;
    }
    if(len==10 || p[5]!=11 || p[6]!=2)return 0;
    uint32_t op=p[8],page=p[9],a=0,b=0;
    if(op==0 || op==3){if(len!=11 || (page>=9 && page!=127) || (op==3 && page!=127))return 0;}
    else if(op==1){if(len!=12 || page>=9 || p[10]>1)return 0;a=p[10];}
    else if(op==2){if(len!=14 || page>=9 || p[10]>=6 || p[11]>15 || p[12]>127)return 0;a=p[10];b=p[11]|(uint32_t)p[12]<<8;}
    else return 0;
    uint32_t ipsr;__asm__ volatile("mrs %0,ipsr":"=r"(ipsr));if(ipsr)return 0;
    POST(3,CP_EVENT,p[7]|op<<8|page<<16|a<<24,b,0);return 1;
}
KEEP uint32_t cp_midi(const uint8_t *packet) {
    if(!available() || !loaded || *(const uint32_t*)packet!=3)return 0;
    uint32_t status=packet[4],cc=packet[5],value=packet[6];
    if((status&240)!=176 || cc>127 || value>127)return 0;
    for(uint32_t i=0;i<54;i++)if(cp_channel[i]==(status&15) && cp_cc[i]==cc && !collision(status&15,cc)) {
        POST(3,CP_RX,i|value<<8,(status&15)|(cc<<8),0);return 1;
    }
    return 0;
}
KEEP void cp_handle(uint32_t *p) {
    load();uint32_t page=VIEW;
    if(p[0]==0 && p[2]>=35 && p[2]<41 && page<9 && cp_mode[page] && available()) {
        uint32_t i=page*6+p[2]-35;int32_t v=cp_value[i]+knob_step(i,(int8_t)p[3]);
        if(v<=0 || v>=127)remainder16[i]=0;
        if(v<0)v=0;if(v>127)v=127;
        if(v!=cp_value[i]) {
            cp_value[i]=(uint8_t)v;redraw(page);
            if(!collision(cp_channel[i],cp_cc[i])){const uint8_t message[]={(uint8_t)(176|cp_channel[i]),cp_cc[i],(uint8_t)v};SEND(message,3,1);}
        }
        p[0]=3;p[1]=0;return;
    }
    if(p[0]!=3)return;
    if(p[1]==CP_TOGGLE){uint32_t pg=p[2];if(pg<9 && VIEW==pg)set_mode(pg,!cp_mode[pg]);return;}
    if(p[1]==CP_RX) {
        uint32_t i=p[2]&255,value=p[2]>>8,ch=p[3]&255,cc=p[3]>>8;
        if(i<54 && value<128 && ch<16 && cc<128 && cp_channel[i]==ch && cp_cc[i]==cc && !collision(ch,cc)) {
            cp_value[i]=(uint8_t)value;if(cp_mode[i/6])redraw(i/6);
        }
        return;
    }
    if(p[1]==KNOB_EVENT && SESSION==2) {
        uint32_t token=p[2]&255,op=p[2]>>8,s=p[3]&255,r=p[3]>>8,status=0;
        if(token>=127 || op>1)return;
        if(!available())status=2;
        else if(op && (s>112 || r>112))status=3;
        else if(op && knob_set(s+16,r)){SAVE();if(pc_overlay()==2 && page<9)DRAW(page);}
        const uint8_t out[]={240,82,0,0,110,16,1,token,status,sensitivity-16,ramp,247};
        SEND(out,sizeof(out),2);return;
    }
    if(p[1]==CP_EVENT && SESSION==2) {
        uint32_t token=p[2]&255,op=(p[2]>>8)&255,pg=(p[2]>>16)&255,a=p[2]>>24,status=0;
        if(token>=127 || (pg>=9 && pg!=127))return;
        if(!available())status=2;
        else if(op==1)status=set_mode(pg,a);
        else if(op==2) {
            uint32_t ch=p[3]&255,cc=p[3]>>8,index=pg*6+a;
            if(pg>=9 || a>=6 || ch>15 || cc>127 || collision(ch,cc))status=3;
            for(uint32_t k=0;!status && k<54;k++)if(k!=index && cp_channel[k]==ch && cp_cc[k]==cc)status=3;
            if(!status && (cp_channel[index]!=ch || cp_cc[index]!=cc)){cp_channel[index]=(uint8_t)ch;cp_cc[index]=(uint8_t)cc;persist();}
        } else if(op!=0 && op!=3)status=3;
        reply(token,status,pg,op);
    }
}
KEEP void cp_poll(void) {
    if(pc_overlay())return;
    uint32_t now=TICKS,ready=LD(&mr_main_ready),pg=VIEW;
    int single=pg<9 && KEY(pg+12)==1;
    /* AUX1+AUX2 remains exclusively the stereo AUX gesture. Only a single
     * selected view key may start a controller toggle. */
    for(uint32_t k=0;single && k<9;k++)if(k!=pg && KEY(k+12)==1)single=0;
    if(!ready || (int32_t)(now-ready)<1000 || !single) {
        if(holding && ready && ++up<3)return;
        holding=fired=up=0;return;
    }
    up=0;uint32_t gap=now-seen;seen=now;
    if(!holding || gap>500 || hold_page!=pg){holding=1;held=now;hold_page=pg;return;}
    if(!fired && now-held>=1500){fired=1;POST(3,CP_TOGGLE,pg,0,0);}
}
