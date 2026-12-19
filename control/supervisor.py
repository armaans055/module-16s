from dataclasses import dataclass



@dataclass(frozen=True)
class Sample:
    cells: tuple = (3.8,) * 16
    temperatures: tuple = (25.,) * 16
    soc: tuple = (.85,) + (.8,) * 15
    bus: float = 0.
    amps: float = 0.
    sensor_ms: int = 0
    can_ms: int = 0
    hvil: bool = True
    pec_ok: bool = True
    feedback: tuple = (False, False, False)
    enable: bool = False
    balance: bool = False


OPEN = (False, False, False)
COMMAND = {
    "idle": OPEN,
    "negative": (True, False, False),
    "precharge": (True, True, False),
    "positive": (True, True, True),
    "run": (True, False, True),
    "opening": OPEN,
    "fault": OPEN
}


def check(s):
    if not s.hvil:
        return "interlock"
    if not s.pec_ok:
        return "packet"
    if not 0 <= s.sensor_ms < 100:
        return "sensor age"
    if not 0 <= s.can_ms < 200:
        return "can age"
    if len(s.feedback) != 3 or any(type(x) is not bool for x in s.feedback):
        return "auxiliary"
    for array, low, high, reason in [
        (s.cells, 3., 4.2, "cell"),
        (s.temperatures, 0., 50., "temperature"),
        (s.soc, 0., 1., "estimate")
    ]:
        if len(array) != 16 or not all(low <= x <= high for x in array):
            return reason
    if not abs(s.amps) <= 10:
        return "current"
    if not 0 <= s.bus <= 1.05 * sum(s.cells):
        return "bus"
    return ""


class Supervisor:
    def __init__(self):
        self.state = "idle"
        self.elapsed = 0
        self.reason = ""
        self.armed = False

    def enter(self, state):
        self.state = state
        self.elapsed = 0

    def trip(self, reason):
        self.reason = reason
        self.enter("fault")
        return OPEN, None

    def tick(self, s):
        if self.state == "fault":
            return OPEN, None
        reason = check(s)
        if reason:
            return self.trip(reason)
        self.elapsed += 10
        matched = s.feedback == COMMAND[self.state]
        ratio = s.bus / sum(s.cells)
        if self.state == "idle":
            if not matched:
                return self.trip("stuck closed")
            if not s.enable:
                self.armed = True
            elif self.armed:
                if ratio > .1:
                    return self.trip("live bus")
                self.armed = False
                self.enter("negative")
            if (not s.enable and s.balance and ratio <= .1 and abs(s.amps) < .1
                    and max(s.temperatures) < 40 and max(s.cells) < 4.1
                    and min(s.cells) > 3.2 and max(s.soc) - min(s.soc) > .004):
                return OPEN, s.soc.index(max(s.soc)) + 1
        elif self.state == "opening":
            if matched:
                self.enter("idle")
            elif self.elapsed >= 100:
                return self.trip("failed open")
        elif not s.enable:
            self.enter("opening")
        elif self.state != "negative" and not s.feedback[0]:
            return self.trip("negative dropped")
        elif self.state == "positive" and not s.feedback[1]:
            return self.trip("precharge dropped")
        elif self.state == "run" and not s.feedback[2]:
            return self.trip("positive dropped")
        elif self.state in ("negative", "precharge") and s.feedback[2]:
            return self.trip("early positive")
        elif self.state == "negative" and (s.feedback[1] or ratio > .1):
            return self.trip("early charge")
        elif self.state in ("positive", "run") and ratio < .95:
            return self.trip("bus collapse")
        elif not matched:
            if self.elapsed >= 100:
                return self.trip("feedback timeout")
        elif self.state == "negative":
            self.enter("precharge")
        elif self.state == "precharge":
            if self.elapsed >= 1000:
                return self.trip("charge timeout")
            if ratio >= .95:
                self.enter("positive")
        elif self.state == "positive":
            self.enter("run")
        return COMMAND[self.state], None
