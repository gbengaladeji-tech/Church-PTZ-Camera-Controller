"""Safety state for logged camera intents. This module owns no device I/O."""
from core import CAMERAS, KEY_MASK, SPEEDS, Controls, Operator, scale_axes
from pins import CHAIN_LOW, INPUT

CHAIN_HIGH_MASK = sum(1 << bit for bit, name in enumerate(INPUT)
                      if name == 'SPARE_TIE_HIGH')


class Session:
    def __init__(self, calibration=None, neutral_ms=500, poll_limit_ms=100):
        self.input = Controls()
        self.operator = Operator()
        self.cal = calibration
        self.neutral_ms = neutral_ms
        self.poll_limit_ms = poll_limit_ms
        self.last_poll = None
        self.menu_delta = 0
        self.neutral_since = None
        self.fault = 'POWER-UP LOCK'
        self.last_fault = self.fault
        self.startup_samples = 0
        self.last_preset = '-'

    def trip(self, detail):
        self.neutral_since = None
        if self.startup_samples or detail != self.fault:
            self.input = Controls()
        self.startup_samples = 0
        if detail == self.fault:
            return []
        self.fault = self.last_fault = detail
        self.last_preset = '-'
        return self.operator.trip(detail)

    def step(self, word, axes, now, *, acknowledge=False, link_fault=False):
        self.menu_delta = 0
        if self.last_poll is not None and not 0 <= now-self.last_poll <= self.poll_limit_ms:
            self.last_poll = now
            return self.trip('SCAN TIMEOUT')
        self.last_poll = now
        if link_fault:
            return self.trip('TEST LINK LOST')
        if (type(word) is not int or not 0 <= word < (1 << len(INPUT))
                or word & (1 << CHAIN_LOW) or word & CHAIN_HIGH_MASK != CHAIN_HIGH_MASK):
            return self.trip('KEY HARNESS WITNESS')
        keys, turns = self.input.sample(word,now)
        self.menu_delta = turns[2]
        try:
            axes_scaled = scale_axes(axes, self.cal)
        except (TypeError,ValueError):
            return self.trip('CALIBRATION / AXIS INVALID')
        self.startup_samples = min(self.startup_samples + 1, 3)
        if any(axes_scaled) or self.input.raw & KEY_MASK or self.input.encoder_moved:
            self.neutral_since=None
        elif self.neutral_since is None:
            self.neutral_since=now
        if self.fault:
            if not (acknowledge and self.startup_samples>=3 and not self.input.stable and self.neutral_since is not None
                    and now-self.neutral_since>=self.neutral_ms):
                return []
            self.fault = None
            self.input.discard_partial_turns()
            self.operator = Operator()
            return []
        if keys:
            held_mask = (self.input.raw | self.input.stable) & KEY_MASK
            held = [name for bit, name in enumerate(INPUT) if held_mask & (1 << bit)]
            presets = sum(name.startswith('PRESET') for name in held)
            if (sum(name.startswith('CAM') for name in held) > 1
                    or sum(name in SPEEDS for name in held) > 1
                    or presets > 1 or ('STORE' in held and presets)):
                return self.trip('conflicting keys')
        if not self.operator.armed and any(axes_scaled) and any(k in CAMERAS for k in keys):
            return self.trip('CENTER STICK BEFORE SELECT')
        old_camera=self.operator.selected
        result=self.operator.keypress(keys)
        if self.operator.selected != old_camera:
            self.last_preset='-'
        if self.operator.fault and self.operator.fault!='SELECTED; ARM AT NEUTRAL':
            self.fault = self.last_fault = self.operator.fault
            self.neutral_since=None
            self.startup_samples=0
            self.input=Controls()
            return result
        if self.operator.armed:
            result += self.operator.turn(turns)
        else:
            self.input.discard_partial_turns(keep_menu=True)
        result += self.operator.motion_scaled(axes_scaled, now)
        if self.operator.fault == 'MOTION SAMPLE TIMEOUT':
            self.fault = self.last_fault = self.operator.fault
            self.neutral_since = None
            self.startup_samples = 0
            self.input = Controls()
        for _,intent in result:
            if isinstance(intent,tuple) and intent[0] in ('PRESET_STORE','PRESET_RECALL'):
                self.last_preset=('%s %d LOCAL' % ('SET' if intent[0]=='PRESET_STORE' else 'RECALL',intent[1]))
        return result
