ENTRY(_start)
MEMORY {
    FLASH (rx) : ORIGIN = 0x08000000, LENGTH = 512K
    RAM (rw) : ORIGIN = 0x20000000, LENGTH = 96K
}
SECTIONS {
    .text : { KEEP(*(.vector)) *(.text*) *(.rodata*) } > FLASH
    .data : { *(.data*) } > RAM
    .bss : { *(.bss*) *(COMMON) } > RAM
    ASSERT(SIZEOF(.data) + SIZEOF(.bss) == 0, "startup requires zero static RAM")
}
