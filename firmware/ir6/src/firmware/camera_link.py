"""Transport-independent camera command and reply state for one commissioned port."""
from core import Replies
from visca_preview import reference_packets


class CameraLink:
    def __init__(self, profile, address, transport, inhibit, timeout_ms):
        if reference_packets(profile, address, 'PAN_TILT_STOP') is None:
            raise ValueError('invalid camera profile')
        if not callable(inhibit) or type(timeout_ms) is not int or timeout_ms <= 0:
            raise ValueError('inhibit and positive reply deadline are required')
        self.profile = profile
        self.address = address
        self.transport = transport
        self.inhibit = inhibit
        self.timeout_ms = timeout_ms
        self.replies = Replies(address)
        self.fault = 'startup lock'
        self.last_activity = None
        self.completed_at = None
        # Bits mark what may still be moving. An ACK alone is insufficient.
        self.live_axes = 0
        self.stopping = 0
        self.inhibit()

    def trip(self, reason, now):
        self.inhibit()
        self.fault = self.replies.fail(reason)
        self.last_activity = now
        return self.fault

    def rearm(self, now, *, acknowledged=False, neutral=False, quiet_ms):
        # Quiet time only makes sense with continuously polled input and an
        # approved upper bound on reply arrival for this specific camera.
        if (not self.fault or acknowledged is not True or neutral is not True
                or type(quiet_ms) is not int or quiet_ms < self.timeout_ms
                or type(now) is not int):
            return False
        if self.last_activity is None:
            self.last_activity = now
            return False
        try:
            drained = self.transport.drained(now)
        except (OSError, ValueError, RuntimeError):
            self.trip('transport drain failed', now)
            return False
        if not drained:
            self.last_activity = now
            return False
        if now - self.last_activity < quiet_ms:
            return False
        self.replies.reset_after_quiet()
        self.fault = None
        return True

    def send(self, intent, now):
        if self.fault:
            raise RuntimeError('camera link locked')
        if self.replies.pending is not None:
            raise RuntimeError('previous command still pending')
        packet = reference_packets(self.profile, self.address, intent)
        if packet is None:
            raise ValueError('command unavailable in the explicit profile')
        self.replies.begin(now, self.timeout_ms)
        try:
            self.transport.write(packet)
            op = intent[0] if isinstance(intent, tuple) else intent
            if op == 'PAN_TILT':
                self.live_axes |= 1
            elif op == 'ZOOM':
                self.live_axes |= 2
            self.stopping = 1 if op == 'PAN_TILT_STOP' else 2 if op == 'ZOOM_STOP' else 0
        except (OSError, ValueError, RuntimeError) as error:
            self.trip('transport write failed', now)
            raise error

    def poll(self, now):
        try:
            data = self.transport.read(now)
        except (OSError, ValueError, RuntimeError):
            return [self.trip('transport read failed', now)]
        if self.fault:
            if data:
                self.last_activity = now
            return []
        # Never allow a prefix received outside the transaction window
        # to turn into a valid ACK for a future request.
        if data and self.replies.pending is None:
            return [self.trip('unexpected reply', now)]
        events = self.replies.receive(data, now)
        if self.replies.pending is None and self.replies.frame:
            return events + [self.trip('residual reply fragment', now)]
        if self.replies.fault:
            self.trip(self.replies.fault, now)
        elif 'complete' in events:
            self.completed_at = now
            self.live_axes &= ~self.stopping
            self.stopping = 0
        return events


class SerialWire:
    """Four port instances may use independent byte streams with an explicit I/O driver."""
    def __init__(self, stream):
        self.stream = stream

    def write(self, packet):
        if self.stream.write(packet) != len(packet):
            raise OSError('partial serial write')

    def read(self, now):
        return self.stream.read(64) or b''

    def drained(self, now):
        return not self.read(now)


class SonyUdpWire:
    """VISCA-over-IP framing for a pre-associated nonblocking datagram endpoint.

    The endpoint must filter source address/port, provide recv(max_bytes)
    returning None when empty, and return the count from send(data).
    Sessions may only begin after model-specific sequence setup.
    """
    def __init__(self, endpoint, initial_sequence):
        if not 0 <= initial_sequence <= 0xffffffff:
            raise ValueError('invalid initial sequence')
        self.endpoint = endpoint
        self.seq = initial_sequence
        self.expected = None

    def write(self, packet):
        seq = self.seq
        self.seq = (seq + 1) & 0xffffffff
        datagram = b'\x01\x00' + len(packet).to_bytes(2, 'big') + seq.to_bytes(4, 'big') + packet
        if self.endpoint.send(datagram) != len(datagram):
            raise OSError('partial datagram')
        self.expected = seq

    def read(self, now):
        # Ignore delayed sequences, but bound work performed in a single poll.
        for _ in range(4):
            data = self.endpoint.recv(25)
            if data is None:
                break
            if len(data) < 8:
                raise ValueError('truncated VISCA datagram')
            if int.from_bytes(data[4:8], 'big') != self.expected:
                continue
            size = int.from_bytes(data[2:4], 'big')
            if data[:2] != b'\x01\x11' or size != len(data) - 8 or not 3 <= size <= 16 or data[-1] != 255 or 255 in data[8:-1]:
                raise ValueError('invalid VISCA reply datagram')
            return data[8:]
        return b''

    def drained(self, now):
        return self.endpoint.recv(25) is None
