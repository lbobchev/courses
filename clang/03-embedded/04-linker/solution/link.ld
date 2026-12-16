ENTRY(_start)

MEMORY
{
    flash (rx)  : ORIGIN = 0x08000000, LENGTH = 1M
    ram   (rwx) : ORIGIN = 0x20000000, LENGTH = 128K
}

_estack = ORIGIN(ram) + LENGTH(ram);

SECTIONS
{
    .vectors : {
        KEEP(*(.vectors))
    } > flash

    .text : {
        *(.text .text.*)
    } > flash

    .rodata : {
        *(.rodata .rodata.*)
    } > flash

    _sidata = LOADADDR(.data);

    .data : {
        _sdata = .;
        *(.data .data.*)
        . = ALIGN(4);
        _edata = .;
    } > ram AT > flash

    .bss (NOLOAD) : {
        _sbss = .;
        *(.bss .bss.*)
        *(COMMON)
        . = ALIGN(4);
        _ebss = .;
    } > ram

    /DISCARD/ : {
        *(.eh_frame*)
        *(.comment)
        *(.note*)
    }
}
