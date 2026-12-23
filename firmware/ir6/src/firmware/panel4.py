"""Read-only Nextion P4. Page identity is a versioned numeric constant."""
END=b'\xff\xff\xff'
BASE=44040
class Panel:
    def __init__(self,uart):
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
            self.buf+=self.uart.read(64) or b''
            # get sys1 uses fixed 8-byte responses. No touch protocol.
            if self.buf:
                if self.probe is None or t-self.probe>650:
                    raise ValueError('panel framing')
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
                for i,s in enumerate(rows[self.page]):
                    cmds.append('t%d.txt="%s"'%(i,s[:27].replace('"',' ')))
                cmds.extend(('sys0=0','get sys1'))
                frame=END.join(c.encode() for c in cmds)+END
                if len(frame)>320 or self.uart.write(frame)!=len(frame):raise OSError('panel write')
                self.last_write=self.probe=t
                self.sent_page=self.page
        except (OSError,RuntimeError,ValueError) as ex:
            self.fail=str(ex)
        return not self.fail and self.last is not None and 0<=t-self.last<1100
