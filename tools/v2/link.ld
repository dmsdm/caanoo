SECTIONS { . = 0x140450; .cave : { batt.o(.text*) batt.o(.rodata*) } /DISCARD/ : { *(.ARM.exidx*) *(.ARM.attributes) *(.comment) *(.note*) } }
