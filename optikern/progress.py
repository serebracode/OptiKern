"""Transient JSON-line progress transport; no stage files or resume state."""
import json
import threading
import time


class ProgressEmitter:
    def __init__(self, stream, interval=.08, clock=time.monotonic):
        self.stream, self.interval, self.clock = stream, interval, clock
        self.last = float('-inf')

    def __call__(self, event):
        now = self.clock()
        terminal = event.get('stage') in ('calibration','pair_start','pair_complete','finishing','complete')
        if terminal or now-self.last >= self.interval:
            self.stream.write(json.dumps(event,ensure_ascii=False)+'\n')
            self.stream.flush()
            self.last = now


class ProgressMailbox:
    """One latest event: a slow UI cannot build up a backlog."""
    def __init__(self):
        self.lock = threading.Lock()
        self.event = None

    def put(self, event):
        with self.lock:self.event = event

    def take(self):
        with self.lock:
            event, self.event = self.event, None
            return event


def read_progress(stream, mailbox):
    try:
        for line in stream:
            try:
                if len(line)>65536:continue
                event=json.loads(line)
                if isinstance(event,dict) and isinstance(event.get('stage'),str):mailbox.put(event)
            except (ValueError,TypeError):continue
    except (OSError,ValueError):pass
    finally:stream.close()
