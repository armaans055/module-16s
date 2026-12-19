#include <stdint.h>
#include <stdbool.h>

enum phase {OFF, NEG, PRE, POS, RUN, DROP, FAIL};
enum fault {OK, COMM, WIRE, CELL, ADC, LOOP, CURRENT, CAN, AUX, LINK, TIMEOUT, DEADLINE, CONFIG, TEMP};
typedef struct {
    uint16_t cell[18];
    int32_t ma;
    uint32_t bus, pack;
    unsigned fb;
    bool hvil, thermal_ok, cool;
    enum fault diag;
} Sample;
typedef struct {
    enum phase phase;
    enum fault fault;
    uint32_t since, last;
    unsigned seq;
    bool seen, enable, armed, pulse, ready;
} Control;

static inline uint16_t pec(const uint8_t *data, unsigned len) {
    uint16_t v = 16;
    while (len--) {
        v ^= (uint16_t)*data++ << 7;
        for (int bit = 0; bit < 8; ++bit)
            v = (v << 1) ^ ((v & 0x4000) ? 0x4599 : 0);
    }
    return v << 1;
}

static inline bool wires(const uint16_t *up, const uint16_t *dn) {
    if (!up[0] || !dn[15]) return false;
    for (unsigned i = 1; i < 16; ++i)
        if ((int)up[i] - dn[i] < -4000) return false;
    return true;
}

static inline void config(uint8_t *a, uint8_t *b, unsigned donor) {
    unsigned mask = donor && donor <= 16 ? 1u << (donor - 1) : 0;
    for (unsigned i = 0; i < 6; ++i) a[i] = b[i] = 0;
    a[0] = 0xfc;
    a[4] = mask;
    a[5] = (mask >> 8) & 15;
    b[0] = 15 | (mask >> 8 & 240);
}

static inline bool receive(Control *c, uint32_t now, uint32_t h, uint32_t fmt, uint32_t data, uint32_t check) {
    if (h != (0x310u << 18) || (fmt & 0x003f0000) != 0x00380000 ||
        (data & 0xffff00fcu) != 0x53420000u || (data & 3) == 3 || check != ~data) return false;
    unsigned seq = data >> 8 & 255;
    if (c->seen && seq != ((c->seq + 1) & 255)) return false;
    c->seen = true;
    c->seq = seq;
    c->enable = data & 1;
    c->pulse = data & 2;
    c->last = now;
    return true;
}

static inline enum fault evaluate(const Sample *s) {
    if (s->diag) return s->diag;
    if (!s->hvil) return LOOP;
    if (s->ma < -10000 || s->ma > 10000) return CURRENT;
    unsigned sum = 0;
    for (unsigned i = 0; i < 16; ++i) {
        if (s->cell[i] < 30000 || s->cell[i] > 42000) return CELL;
        sum += s->cell[i];
    }
    if (s->cell[16] > 500 || s->cell[17] > 500) return CELL;
    if (s->pack + 1500 < sum / 10 || s->pack > sum / 10 + 1500 ||
        s->bus * 100 > s->pack * 105) return LINK;
    if (!s->thermal_ok) return TEMP;
    return OK;
}

static inline unsigned step(Control *c, const Sample *s, uint32_t now) {
    static const unsigned command[] = {0, 1, 3, 7, 5, 0, 0};
    if (c->phase == FAIL) return 0;
    enum fault fault = evaluate(s);
    unsigned dt = now - c->since;
    enum phase next = c->phase;
    bool charged = s->bus * 100 >= s->pack * 95;
    if (fault) goto stop;
    if (c->seen && now - c->last >= 200) { fault = CAN; goto stop; }
    if (c->phase == OFF) {
        if (s->fb) fault = AUX;
        else if (c->seen && !c->enable && !c->pulse) { c->armed = true; c->ready = true; }
        else if (c->enable && c->armed) {
            c->armed = false;
            if (s->bus * 10 > s->pack) fault = LINK;
            else next = NEG;
        }
    } else if (c->phase == DROP) {
        if (!s->fb) next = OFF;
        else if (dt >= 100) fault = AUX;
    } else if (!c->enable) next = DROP;
    else if (c->phase == NEG && (s->fb & 6 || s->bus * 10 > s->pack)) fault = AUX;
    else if (c->phase == PRE && (!(s->fb & 1) || (s->fb & 4))) fault = AUX;
    else if (c->phase == POS && (s->fb & 3) != 3) fault = AUX;
    else if (c->phase == RUN && (s->fb & 5) != 5) fault = AUX;
    else if ((c->phase == POS || c->phase == RUN) && !charged) fault = LINK;
    else if (c->phase == PRE && dt >= 1000) fault = TIMEOUT;
    else if (s->fb != command[c->phase]) {
        if (dt >= 100) fault = AUX;
    } else if (c->phase == NEG) next = PRE;
    else if (c->phase == PRE && charged) next = POS;
    else if (c->phase == POS) next = RUN;
stop:
    if (fault) {
        c->fault = fault;
        next = FAIL;
    }
    if (c->phase != next) c->since = now;
    c->phase = next;
    return command[next];
}

static inline bool temperatures(Sample *s, const uint16_t *raw) {
    uint32_t ref = raw[5];
    s->cool = false;
    s->thermal_ok = false;
    if (ref < 29000 || ref > 31000 || raw[9] < 22500 || raw[9] > 27500) return false;
    unsigned min = 10000;
    for (unsigned i = 0; i < 9; ++i) {
        if (i == 5) continue;
        unsigned ratio = 10000u * raw[i] / ref;
        if (ratio < 2938 || ratio > 7383) return false;
        if (ratio < min) min = ratio;
    }
    s->cool = min >= 3675;
    s->thermal_ok = true;
    return true;
}

static inline unsigned donor_request(Control *c, const Sample *s, uint32_t now) {
    if (!c->pulse) return 0;
    bool allowed = c->ready && c->armed && !c->enable && c->seen && now - c->last < 100;
    c->ready = false;
    c->armed = false;
    if (!allowed || c->phase != OFF || s->fb || evaluate(s) || !s->cool ||
        s->bus * 10 > s->pack || s->ma <= -100 || s->ma >= 100) return 0;
    unsigned j = 0, lo = s->cell[0];
    for (unsigned i = 1; i < 16; ++i) {
        if (s->cell[i] < lo) lo = s->cell[i];
        if (s->cell[i] > s->cell[j]) j = i;
    }
    if (lo <= 32000 || s->cell[j] >= 41000 || s->cell[j] - lo < 200) return 0;
    return j + 1;
}

typedef struct {
    bool (*write)(unsigned);
    void (*wait)(unsigned);
    bool (*interlock)(void);
} PulseIO;

static inline bool exercise(PulseIO io, unsigned donor) {
    if (!donor || donor > 16 || !io.interlock()) return false;
    bool ok = io.write(donor);
    for (int i = 0; ok && i < 20; ++i) {
        io.wait(100);
        ok = io.interlock();
    }
    return io.write(0) && ok;
}
