.syntax unified
.thumb
.cpu cortex-m7
.section .text.sc_save_original,"ax",%progbits
.global sc_save_original
.type sc_save_original,%function
.thumb_func
sc_save_original:
 push {r4-r6,lr}
 mov r4,r0
 b.w sc_save_resume
.section .text.sc_recall_original,"ax",%progbits
.global sc_recall_original
.type sc_recall_original,%function
.thumb_func
sc_recall_original:
 push {r4,r5,r7,lr}
 mov r4,r0
 b.w sc_recall_resume
.section .text.sc_led_original,"ax",%progbits
.global sc_led_original
.type sc_led_original,%function
.thumb_func
sc_led_original:
 push {r4-r7,lr}
 sub sp,#4
 b.w sc_led_resume
