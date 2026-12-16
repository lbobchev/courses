ENTRY(_start)

MEMORY
{
    flash (rx)  : ORIGIN = 0x08000000, LENGTH = 1M
    ram   (rwx) : ORIGIN = 0x20000000, LENGTH = 128K
}

_estack = ORIGIN(ram) + LENGTH(ram);

/* Placeholders so that the starter links. Delete them when tasks 2 and 3 define the real symbols. */
_sidata = 0;
_sdata = 0;
_edata = 0;
_sbss = 0;
_ebss = 0;

SECTIONS
{
    /* TODO(1): place .vectors (KEEP(*(.vectors))), then .text, then .rodata in flash. */

    /* TODO(2): .data runs in ram but is stored in flash: "} > ram AT > flash".
       Set _sidata = LOADADDR(.data), _sdata at the start and _edata (4-byte aligned) at the end. */

    /* TODO(3): .bss (NOLOAD) in ram with _sbss at the start and _ebss (4-byte aligned) at the end. */

    /* TODO(4): /DISCARD/ : { *(.eh_frame*) *(.comment) *(.note*) } */
}
