; Dynamic x64 runtime trampolines for dxgi.dll proxy exports.
; Resolves the real System32\dxgi.dll procedure at runtime (works on Windows 10 & 11
; and any Windows installation drive) while preserving all Win64 ABI argument registers
; (RCX, RDX, R8, R9, XMM0..XMM3) and caller stack layout for a clean tail-jump.

EXTERN dtcs_resolve_dxgi_slot:PROC
EXTERN dtcs_resolve_inlined_outfit:PROC

.code

ALIGN 16
dtcs_dxgi_trampoline_common PROC FRAME
    ; On entry: RSP == 8 (mod 16), EAX == export slot index (0..19).
    ; Allocate 0x88 (136) bytes so RSP == 0 (mod 16) before calling C++ resolver:
    ;   [rsp + 00h..1Fh] = 32-byte Win64 home/shadow space
    ;   [rsp + 20h..3Fh] = saved RCX, RDX, R8, R9
    ;   [rsp + 40h..7Fh] = saved XMM0, XMM1, XMM2, XMM3
    ;   [rsp + 80h..87h] = 8-byte alignment padding
    sub     rsp, 88h
    .allocstack 88h
    .endprolog

    mov     qword ptr [rsp + 20h], rcx
    mov     qword ptr [rsp + 28h], rdx
    mov     qword ptr [rsp + 30h], r8
    mov     qword ptr [rsp + 38h], r9
    movups  xmmword ptr [rsp + 40h], xmm0
    movups  xmmword ptr [rsp + 50h], xmm1
    movups  xmmword ptr [rsp + 60h], xmm2
    movups  xmmword ptr [rsp + 70h], xmm3

    mov     ecx, eax
    call    dtcs_resolve_dxgi_slot

    mov     rcx, qword ptr [rsp + 20h]
    mov     rdx, qword ptr [rsp + 28h]
    mov     r8,  qword ptr [rsp + 30h]
    mov     r9,  qword ptr [rsp + 38h]
    movups  xmm0, xmmword ptr [rsp + 40h]
    movups  xmm1, xmmword ptr [rsp + 50h]
    movups  xmm2, xmmword ptr [rsp + 60h]
    movups  xmm3, xmmword ptr [rsp + 70h]

    add     rsp, 88h
    test    rax, rax
    jz      dtcs_dxgi_missing_export
    jmp     rax

dtcs_dxgi_missing_export:
    ; Optional OS-version-specific export missing on this Windows build (e.g., Win11 export on Win10):
    ; return E_NOTIMPL (0x80004001) safely instead of crashing.
    mov     eax, 80004001h
    ret
dtcs_dxgi_trampoline_common ENDP

DTCS_DXGI_SLOT MACRO name, idx
    ALIGN 16
    PUBLIC name
name PROC
    mov     eax, idx
    jmp     dtcs_dxgi_trampoline_common
name ENDP
ENDM

DTCS_DXGI_SLOT dtcs_dxgi_slot_00, 0
DTCS_DXGI_SLOT dtcs_dxgi_slot_01, 1
DTCS_DXGI_SLOT dtcs_dxgi_slot_02, 2
DTCS_DXGI_SLOT dtcs_dxgi_slot_03, 3
DTCS_DXGI_SLOT dtcs_dxgi_slot_04, 4
DTCS_DXGI_SLOT dtcs_dxgi_slot_05, 5
DTCS_DXGI_SLOT dtcs_dxgi_slot_06, 6
DTCS_DXGI_SLOT dtcs_dxgi_slot_07, 7
DTCS_DXGI_SLOT dtcs_dxgi_slot_08, 8
DTCS_DXGI_SLOT dtcs_dxgi_slot_09, 9
DTCS_DXGI_SLOT dtcs_dxgi_slot_10, 10
DTCS_DXGI_SLOT dtcs_dxgi_slot_11, 11
DTCS_DXGI_SLOT dtcs_dxgi_slot_12, 12
DTCS_DXGI_SLOT dtcs_dxgi_slot_13, 13
DTCS_DXGI_SLOT dtcs_dxgi_slot_14, 14
DTCS_DXGI_SLOT dtcs_dxgi_slot_15, 15
DTCS_DXGI_SLOT dtcs_dxgi_slot_16, 16
DTCS_DXGI_SLOT dtcs_dxgi_slot_17, 17
DTCS_DXGI_SLOT dtcs_dxgi_slot_18, 18
DTCS_DXGI_SLOT dtcs_dxgi_slot_19, 19

; Runtime stub called from the 35-byte patched inlined walker outfit selection block
; (dirttown.exe RVA 0x00e036b5..0x00e036d7).
;   Inputs:  RSI = Game*, EDX = walker_idx
;   Output:  EAX = resolved outfit index for this walker slot
; Preserves all Win64 non-volatile registers AND all volatile registers except RAX (return)
; and RDX (already overwritten by the caller's `mov edx, dword ptr [rsp + 0x80]`).
ALIGN 16
PUBLIC dtcs_inlined_outfit_stub
dtcs_inlined_outfit_stub PROC FRAME
    push    rbp
    .pushreg rbp
    mov     rbp, rsp
    .setframe rbp, 0
    .endprolog

    ; Unconditionally align RSP to 16 bytes and allocate 0xB0 (176) bytes:
    ;   [rsp + 00h..1Fh] = 32-byte Win64 shadow/home space
    ;   [rsp + 20h..47h] = saved RCX, R8, R9, R10, R11 (40 bytes)
    ;   [rsp + 48h..4Fh] = 8-byte padding for 16-byte XMM alignment
    ;   [rsp + 50h..AFh] = saved XMM0..XMM5 (96 bytes)
    and     rsp, -16
    sub     rsp, 0B0h

    mov     qword ptr [rsp + 20h], rcx
    mov     qword ptr [rsp + 28h], r8
    mov     qword ptr [rsp + 30h], r9
    mov     qword ptr [rsp + 38h], r10
    mov     qword ptr [rsp + 40h], r11
    movaps  xmmword ptr [rsp + 50h], xmm0
    movaps  xmmword ptr [rsp + 60h], xmm1
    movaps  xmmword ptr [rsp + 70h], xmm2
    movaps  xmmword ptr [rsp + 80h], xmm3
    movaps  xmmword ptr [rsp + 90h], xmm4
    movaps  xmmword ptr [rsp + 0A0h], xmm5

    ; dtcs_resolve_inlined_outfit(const void* game /*RCX*/, int32_t walkerIdx /*EDX*/)
    mov     rcx, rsi
    call    dtcs_resolve_inlined_outfit

    mov     rcx, qword ptr [rsp + 20h]
    mov     r8,  qword ptr [rsp + 28h]
    mov     r9,  qword ptr [rsp + 30h]
    mov     r10, qword ptr [rsp + 38h]
    mov     r11, qword ptr [rsp + 40h]
    movaps  xmm0, xmmword ptr [rsp + 50h]
    movaps  xmm1, xmmword ptr [rsp + 60h]
    movaps  xmm2, xmmword ptr [rsp + 70h]
    movaps  xmm3, xmmword ptr [rsp + 80h]
    movaps  xmm4, xmmword ptr [rsp + 90h]
    movaps  xmm5, xmmword ptr [rsp + 0A0h]

    lea     rsp, [rbp]
    pop     rbp
    ret
dtcs_inlined_outfit_stub ENDP

END
