"""Read-only Nextion P5. Page identity is a versioned numeric constant."""
END=b'\xff\xff\xff'
BASE=45050
class Panel:
    def __init__(self,uart,wire_timing=False):
        self.wire_timing=wire_timing
        self.clock=None
        self.tx_len=0
        self.uart=uart
        self.page=0
        self.last=None
        self.probe=None
        self.last_write=-500
        self.buf=b''
        self.fail=None
        self.confirmed=None
    def cycle(self,t,rows,delta=0):
        if self.fail:return False
        try:
            if type(t)!=int or t<0 or (self.clock is not None and t<self.clock):
                raise ValueError('panel clock')
            self.clock=t
            if self.last is not None and t-self.last>=1100:
                raise ValueError('panel stale')
            self.buf+=self.uart.read(64) or b''
            # get sys1 uses fixed 8-byte responses. No touch protocol.
            if self.buf:
                if self.probe is None or t-self.probe>650:
                    raise ValueError('panel framing')
                # 9600 baud, 8N1. Allow 5 percent fast clocks and 2 ms timestamp quantization.
                if self.wire_timing and (t-self.probe+2)*10080 < (self.tx_len+len(self.buf))*10000:
                    raise ValueError('panel early reply')
                expected=b'\x71'+(BASE+self.sent_page).to_bytes(4,'little')+END
                if not expected.startswith(self.buf):
                    raise ValueError('panel response')
            if len(self.buf)==8:
                self.buf=b''
                self.last=t
                self.confirmed=self.sent_page
                self.probe=None
            self.page=(self.page+delta)%3
            if self.probe is not None and t-self.probe>650:raise ValueError('panel timeout')
            if self.probe is None and t-self.last_write>=400:
                cmds=[]
                if self.confirmed!=self.page:cmds.append('page '+str(self.page))
                if len(rows)!=3 or len(rows[self.page])!=6:raise ValueError('panel rows')
                for i,s in enumerate(rows[self.page]):
                    if type(s)!=str or any(ord(c)<32 or ord(c)>126 or c in ('"',chr(92)) for c in s):
                        raise ValueError('panel text')
                    cmds.append('t%d.txt="%s"'%(i,s[:27].replace('"',' ')))
                cmds.extend(('sys0=0','get sys1'))
                frame=END.join(c.encode() for c in cmds)+END
                if len(frame)>320 or self.uart.write(frame)!=len(frame):raise OSError('panel write')
                self.tx_len=len(frame)
                self.last_write=self.probe=t
                self.sent_page=self.page
        except (OSError,RuntimeError,ValueError,TypeError,IndexError) as ex:
            self.fail=str(ex)
        return not self.fail and self.last is not None and 0<=t-self.last<1100
