# Use only with the approved isolated target and matching ELF. No flash command.
target extended-remote localhost:3333
monitor halt
info registers
x/8wx 0x10000000
x/wx 0x40058008
compare-sections .text
# Stay halted. Follow approved recovery and isolate power before removal.
