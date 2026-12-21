.section .rodata.str1.8,"aMS",@progbits,1
.balign 8
.global sst_pool_anchor
.hidden sst_pool_anchor
sst_pool_anchor:
.incbin "pool.bin"
