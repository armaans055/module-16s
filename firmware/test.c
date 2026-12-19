#include "controller.h"
#include <assert.h>
#include <stdio.h>

static Sample nominal(void) {
    Sample s = {.pack = 60800, .thermal_ok = true, .hvil = true};
    for (int i = 0; i < 16; ++i) s.cell[i] = 38000;
    return s;
}

static bool frame(Control *c, unsigned ms, unsigned seq, bool on) {
    unsigned word = 0x53420000u | (seq << 8) | on;
    return receive(c, ms, 0x310u << 18, 0x380000, word, ~word);
}

int main(void) {
    uint8_t cmd[] = {0, 1};
    assert(pec(cmd, 2) == 0x3d6e);
    for (unsigned n = 0; n < 19; ++n) {
        uint8_t a[6], b[6];
        config(a, b, n);
        unsigned mask = a[4] | a[5] << 8 | (b[0] & 240) << 8;
        assert(mask == (n && n <= 16 ? 1u << (n - 1) : 0));
        assert(!b[1]);
    }
    puts("pass command PEC and 19 donor selections");
    Sample s = nominal(), d = nominal();
    assert(wires(s.cell, d.cell));
    for (int i = 0; i < 16; ++i) {
        s.cell[i] = 0;
        assert(!wires(s.cell, d.cell));
        s.cell[i] = 38000;
    }
    d.cell[15] = 0;
    assert(!wires(s.cell, d.cell));
    puts("pass open wire arithmetic including endpoint heuristic");
    Control c = {0};
    assert(frame(&c, 0, 255, true));
    assert(!step(&c, &s, 0));
    assert(!frame(&c, 1, 255, true));
    assert(!frame(&c, 1, 1, true));
    assert(!receive(&c, 1, 0x310u << 18, 0x380000, 0x53420000, 0));
    assert(frame(&c, 1, 0, false));
    assert(!step(&c, &s, 1));
    assert(frame(&c, 10, 1, true));
    assert(step(&c, &s, 10) == 1);
    s.fb = 1;
    assert(step(&c, &s, 20) == 3);
    s.fb = 3;
    s.bus = 57000;
    assert(step(&c, &s, 30) == 3);
    s.bus = 58000;
    assert(step(&c, &s, 40) == 7);
    s.fb = 7;
    assert(step(&c, &s, 50) == 5);
    s.fb = 5;
    assert(step(&c, &s, 60) == 5);
    puts("pass sequence wrap startup interlock and contactor order");
    Control stale = c;
    assert(!step(&stale, &s, 210) && stale.fault == CAN);
    assert(frame(&c, 70, 2, false));
    assert(!step(&c, &s, 70) && c.phase == DROP);
    s.fb = 0;
    assert(!step(&c, &s, 80) && c.phase == OFF);
    s.bus = 0;
    Control pre = {.phase = PRE, .seen = true, .enable = true, .last = 990};
    s.fb = 3;
    assert(!step(&pre, &s, 1000) && pre.fault == TIMEOUT);
    assert(!step(&pre, &s, 1001) && pre.fault == TIMEOUT);
    s.fb = 1;
    assert(!step(&c, &s, 90) && c.fault == AUX);
    puts("pass stale bus shutdown timeout fault latch and welded feedback");
    s = nominal();
    s.thermal_ok = false;
    assert(evaluate(&s) == TEMP);
    s.hvil = false;
    assert(evaluate(&s) == LOOP);
    s.hvil = true;
    s.ma = -10001;
    assert(evaluate(&s) == CURRENT);
    s.ma = 0;
    s.cell[17] = 501;
    assert(evaluate(&s) == CELL);
    s.cell[17] = 0;
    s.pack = 58000;
    assert(evaluate(&s) == LINK);
    s.diag = COMM;
    assert(evaluate(&s) == COMM);
    puts("pass temperature HVIL overcurrent channel mask pack mismatch and communication faults");
}
