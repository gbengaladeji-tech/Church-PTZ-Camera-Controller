"""Dispatch guarded operator intents to explicitly commissioned links."""


STOP_FAMILIES = {'PAN_TILT_STOP': 'PAN_TILT', 'ZOOM_STOP': 'ZOOM', 'FOCUS_STOP': 'FOCUS'}


def admit(queue, now, intent, limit):
    """Retain the oldest STOP barrier and the latest subsequent axis demand."""
    name = intent[0] if isinstance(intent, tuple) else intent
    stop = name in STOP_FAMILIES
    family = STOP_FAMILIES.get(name, name)
    # A fresh STOP cancels deferred movement, even if a STOP is already queued.
    queue[:] = [row for row in queue if row[1] != family or row[2]]
    if stop and any(row[1] == family for row in queue):
        return True
    if len(queue) >= limit:
        return False
    entry = (now, family, stop, intent)
    if stop:
        queue.insert(0, entry)
    else:
        queue.append(entry)
    return True


class RoutedControl:
    def __init__(self, session, links, inhibit, *, max_queue_ms):
        if type(max_queue_ms) is not int or max_queue_ms <= 0:
            raise ValueError('explicit queue deadline required')
        self.session = session
        self.links = dict(links)
        self.inhibit = inhibit
        self.ack_down = False
        self.max_queue_ms = max_queue_ms
        self.pending = {camera: [] for camera in self.links}

    def trip(self, reason):
        self.inhibit()
        for queue in self.pending.values():
            queue.clear()
        self.session.trip(reason)
        return []

    def cycle(self, word, axes, now, *, acknowledge=False):
        # Consume the edge even on a faulted cycle. Never defer consent.
        edge = acknowledge is True and not self.ack_down
        self.ack_down = bool(acknowledge)
        for camera, link in self.links.items():
            try:
                link.poll(now)
            except (ValueError, OSError, RuntimeError):
                return self.trip('CAMERA POLL FAILED ' + camera)
            if getattr(link, 'fault', None):
                return self.trip('CAMERA LINK ' + camera)
        intents = self.session.step(word, axes, now, acknowledge=edge)
        if self.session.fault:
            # Session.step already owns its lock timer. Re-tripping it here
            # would discard every good neutral sample during recovery.
            self.inhibit()
            for queue in self.pending.values():
                queue.clear()
            return []
        selected = self.session.operator.selected
        for camera, queue in self.pending.items():
            if camera != selected:
                queue[:] = [entry for entry in queue if entry[2]]
        for camera, intent in intents:
            if isinstance(intent, tuple) and intent[0] == 'MENU_LOCAL':
                continue
            link = self.links.get(camera)
            if link is None or link.fault:
                return self.trip('CAMERA ROUTE UNAVAILABLE')
            queue = self.pending[camera]
            name = intent[0] if isinstance(intent, tuple) else intent
            if camera != selected and name not in STOP_FAMILIES:
                return self.trip('CAMERA SELECTION MISMATCH')
            if not admit(queue, now, intent, 4):
                return self.trip('CAMERA COMMAND QUEUE FULL')
        # Validate every route before the first write, independent of dict order.
        # While a STOP is queued or another head is completing its last
        # command, allow only STOPs. A protocol reply is not physical proof.
        barrier = False
        for camera, queue in self.pending.items():
            if any(not 0 <= now - row[0] <= self.max_queue_ms for row in queue):
                return self.trip('CAMERA COMMAND QUEUE EXPIRED')
            if any(row[2] for row in queue) or (
                    camera != selected and self.links[camera].replies.pending is not None):
                barrier = True
        sent = []
        for camera, queue in self.pending.items():
            if not queue:
                continue
            link = self.links[camera]
            if barrier and not queue[0][2]:
                continue
            if link.replies.pending is not None:
                continue
            intent = queue.pop(0)[-1]
            try:
                link.send(intent, now)
            except (RuntimeError, ValueError, OSError):
                return self.trip('CAMERA COMMAND UNAVAILABLE')
            sent.append((camera, intent))
        return sent
