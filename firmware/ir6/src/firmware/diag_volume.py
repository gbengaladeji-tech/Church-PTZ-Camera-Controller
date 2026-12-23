"""Mount the diagnostic config volume without auto-formatting previous data."""
import vfs
from rp2 import Flash

status = 'UNMOUNTED'


def mount():
    global status
    try:
        vfs.mount(vfs.VfsLfs2(Flash(), progsize=256), '/')
        status = 'MOUNTED'
    except OSError as error:
        status = 'UNMOUNTED (%s)' % error.args[0]
    return status


def initialize_blank():
    """Provision an erased VFS region only. A failed mount cannot authorize erasure."""
    if status == 'MOUNTED':
        raise ValueError('existing configuration volume is mounted')
    flash = Flash()
    blocks = flash.ioctl(4, 0)
    block_size = flash.ioctl(5, 0)
    sample = bytearray(block_size)
    for number in range(blocks):
        result = flash.readblocks(number, sample)
        if result not in (None, 0):
            raise OSError('flash blank check failed')
        if any(byte != 255 for byte in sample):
            raise ValueError('volume contains data; preserve and investigate it')
    vfs.VfsLfs2.mkfs(flash, progsize=256)
    return mount()
