.syntax unified
.thumb
.cpu cortex-m7
.section .text.cp_ring_original,"ax",%progbits
.global cp_ring_original
.type cp_ring_original,%function
.thumb_func
cp_ring_original:
 push.w {r4-r8,lr}
 b.w cp_ring_resume
.section .text.cp_midi_hook,"axR",%progbits
.global cp_midi_hook
.type cp_midi_hook,%function
.thumb_func
cp_midi_hook:
 push {r0-r4,lr}
 bl cp_midi
 cmp r0,#0
 pop.w {r0-r4,lr}
 bne 1f
 push {r4-r7,lr}
 sub sp,#4
 b.w cp_midi_resume
1: bx lr

.section .text.cp_draw_original,"ax",%progbits
.global cp_draw_original
.type cp_draw_original,%function
.thumb_func
cp_draw_original:
 cmp r0,#8
 it hi
 bxhi lr
 b.w cp_draw_resume
