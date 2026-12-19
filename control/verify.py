from pathlib import Path
import csv
import math
from supervisor import Supervisor, Sample, OPEN


root = Path(__file__).parent
tests = []
trace = []


def scenario(name, expected="", inject=None):
    ctrl = Supervisor()
    coils = OPEN
    bus = 0.
    states = []
    for ms in range(0, 1500, 10):
        feedback = coils
        if name == "no pickup":
            feedback = OPEN
        if name == "stuck opening" and ms >= 910:
            feedback = (True, False, True)
        if feedback[2]:
            bus = 60.8
        elif feedback[1] and name != "broken resistor":
            bus = 60.8 - (60.8 - bus) * math.exp(-.01 / (100 * .001))
        values = dict(enable=10 <= ms < 900 or name == "broken resistor" and ms >= 10,
                      balance=True, bus=bus, feedback=feedback)
        if name == "live start" and ms == 10:
            values.update(bus=32.)
        if name == "welded" and ms == 0:
            values.update(feedback=(True, False, False))
        if name == "early closure" and ms == 30:
            values.update(feedback=(True, True, True))
        if ms == 600 and inject:
            assert ctrl.state == "run"
            values.update(inject)
        coils, donor = ctrl.tick(Sample(**values))
        states.append(ctrl.state)
        if name == "normal":
            trace.append([ms, round(bus, 5), ctrl.state, *map(int, coils), donor])
        if ctrl.reason:
            assert coils == OPEN and donor is None
            assert ctrl.tick(Sample()) == (OPEN, None)
            assert ctrl.state == "fault"
            break
        if ms > 0:
            assert donor is None
        if coils[2]:
            assert bus >= .95 * 60.8
    assert ctrl.reason == expected, (name, ctrl.reason)
    if not expected:
        assert list(dict.fromkeys(states)) == ["idle", "negative", "precharge", "positive", "run", "opening"]
        assert ctrl.state == "idle"
    tests.append([name, ms, ctrl.reason or ctrl.state, "pass"])


scenario("normal")
scenario("welded", "stuck closed")
scenario("live start", "live bus")
scenario("broken resistor", "charge timeout")
scenario("no pickup", "feedback timeout")
scenario("early closure", "early positive")
scenario("stuck opening", "failed open")
for name, reason, change in [
    ("disconnect", "interlock", dict(hvil=False)),
    ("bad pec", "packet", dict(pec_ok=False)),
    ("old sample", "sensor age", dict(sensor_ms=100)),
    ("lost command", "can age", dict(can_ms=200)),
    ("high current", "current", dict(amps=-11)),
    ("missing value", "cell", dict(cells=(3.7,) * 15)),
    ("hot", "temperature", dict(temperatures=(51.,) * 16)),
    ("undervoltage", "cell", dict(cells=(2.99,) * 16)),
    ("overvoltage", "cell", dict(cells=(4.21,) * 16)),
    ("invalid soc", "estimate", dict(soc=(float("nan"),) * 16)),
    ("bus sag", "bus collapse", dict(bus=10)),
    ("aux lost", "positive dropped", dict(feedback=(True, False, False)))
]:
    scenario(name, reason, change)
for name, change, donor in [
    ("rest", {}, 1),
    ("balanced", dict(soc=(.8,) * 16), None),
    ("warm", dict(temperatures=(40.,) * 16), None),
    ("load", dict(amps=.1), None),
    ("startup enable", dict(enable=True), None),
    ("stale balance", dict(can_ms=201), None)
]:
    assert Supervisor().tick(Sample(balance=True, **change)) == (OPEN, donor)
    tests.append([name, 0, f"donor {donor}", "pass"])
for filename, labels, rows in [
    ("tests.csv", "test,ms,outcome,status", tests),
    ("startup.csv", "ms,bus_V,state,negative,precharge,positive,donor", trace)
]:
    with (root / filename).open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(labels.split(","))
        writer.writerows(rows)
print(len(tests), "scenarios passed")
