.syntax unified
.thumb
.cpu cortex-m7
.section .text.pc_pad_original,"ax",%progbits
.global pc_pad_original
.type pc_pad_original,%function
.thumb_func
pc_pad_original:
 push {r4-r7,lr}
 sub sp,#4
 b.w pc_pad_resume
.section .text.pc_mute_original,"ax",%progbits
.global pc_mute_original
.type pc_mute_original,%function
.thumb_func
pc_mute_original:
 push {r4-r6,lr}
 movw r6,#0x6840
 b.w pc_mute_resume
