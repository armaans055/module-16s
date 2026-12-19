#include "controller.h"
#include <assert.h>
#include <stdio.h>

static unsigned trace[2], elapsed, count, fault;

static bool write_mock(unsigned donor) {
    assert(count < 2);
    trace[count++] = donor;
    return count != fault;
}

static void delay_mock(unsigned us) {
    elapsed += us;
}

static bool interlock_mock(void) {
    return fault != 3 || elapsed < 500;
}

int main(void) {
    Sample s = {.hvil = true, .pack = 60900};
    for (int i = 0; i < 16; ++i) s.cell[i] = 38000;
    s.cell[15] = 39000;
    uint16_t raw[10] = {15000,15000,15000,15000,15000,30000,15000,15000,15000,25000};
    for (int i = 0; i < 10; ++i) {
        uint16_t old = raw[i];
        raw[i] = 0;
        assert(!temperatures(&s, raw));
        raw[i] = old;
    }
    raw[6] = 10000;
    assert(temperatures(&s, raw) && !s.cool);
    raw[6] = 15000;
    assert(temperatures(&s, raw) && s.cool);
    Control c = {0};
    unsigned data = 0x53420002;
    assert(receive(&c, 0, 0x310u << 18, 0x380000, data, ~data));
    assert(!step(&c, &s, 0) && !donor_request(&c, &s, 0));
    data = 0x53420100;
    assert(receive(&c, 10, 0x310u << 18, 0x380000, data, ~data));
    assert(!step(&c, &s, 10));
    data = 0x53420202;
    assert(receive(&c, 20, 0x310u << 18, 0x380000, data, ~data));
    assert(!step(&c, &s, 20));
    Control armed = c;
    unsigned donor = donor_request(&c, &s, 20);
    assert(donor == 16 && !donor_request(&c, &s, 21));
    for (int i = 0; i < 8; ++i) {
        Sample t = s;
        Control a = armed;
        if (i == 0) t.hvil = false;
        if (i == 1) t.cool = false;
        if (i == 2) t.ma = 100;
        if (i == 3) t.fb = 1;
        if (i == 4) t.bus = 9000;
        if (i == 5) t.cell[15] = 38001;
        if (i == 6) t.diag = WIRE;
        if (i == 7) a.phase = RUN;
        assert(!donor_request(&a, &t, 20));
    }
    for (fault = 0; fault < 4; ++fault) {
        elapsed = count = 0;
        bool ok = exercise((PulseIO){write_mock, delay_mock, interlock_mock}, donor);
        assert(ok == (fault == 0));
        assert(count == 2 && trace[0] == 16 && !trace[1]);
        assert(elapsed == (fault == 1 ? 0u : fault == 3 ? 500u : 2000u));
    }
    puts("pass ten auxiliary failures, single pulse, eight inhibitions and mock IO write, clear and interlock faults");
}
