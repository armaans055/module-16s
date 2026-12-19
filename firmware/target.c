#include "st.h"
#include "controller.h"

#if defined(ISOLATED_HIL)
static const bool released = true;
#else
static const bool released = false;
#endif

static uint32_t cycles(void) {
    return DWT->CYCCNT;
}

static void delay(unsigned us) {
    unsigned start = cycles();
    while (cycles() - start < 16 * us) {}
}

static void coils(unsigned mask) {
    unsigned out = released ? mask & 7 : 0;
    GPIOC->BSRR = ((7u ^ out) << 16) | out;
}

static void halt(void) {
    coils(0);
    for (;;) {}
}

static void waitbit(volatile uint32_t *r, unsigned mask, bool set) {
    uint32_t start = cycles();
    while (!!(*r & mask) != set)
        if (cycles() - start > 32000) halt();
}

static void mode(GPIO_TypeDef *g, unsigned pin, unsigned value) {
    g->MODER = (g->MODER & ~(3u << (pin * 2))) | (value << (pin * 2));
}

static void init(void) {
    CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;
    DWT->CTRL |= DWT_CTRL_CYCCNTENA_Msk;
    RCC->AHB2ENR |= RCC_AHB2ENR_GPIOAEN | RCC_AHB2ENR_GPIOBEN | RCC_AHB2ENR_GPIOCEN | RCC_AHB2ENR_ADC12EN;
    RCC->CCIPR = RCC_CCIPR_FDCANSEL_1;
    RCC->APB1ENR1 |= RCC_APB1ENR1_FDCANEN;
    RCC->APB2ENR |= RCC_APB2ENR_SPI1EN;
    coils(0);
    for (int i = 0; i < 3; ++i) mode(GPIOC, i, 1);
    mode(GPIOC, 3, 0);
    GPIOC->PUPDR = 2u << 6;
    for (int i = 10; i <= 12; ++i) mode(GPIOB, i, 0);
    GPIOB->PUPDR |= 42u << 20;
    GPIOA->BSRR = 16;
    mode(GPIOA, 4, 1);
    GPIOA->AFR[0] = 0x55500000;
    GPIOA->AFR[1] = (GPIOA->AFR[1] & ~0xff000u) | 0x99000;
    for (int i = 5; i <= 7; ++i) mode(GPIOA, i, 2);
    mode(GPIOA, 11, 2);
    mode(GPIOA, 12, 2);
    SPI1->CR2 = SPI_CR2_FRXTH | (7u << SPI_CR2_DS_Pos);
#if defined(RANGE_TEST) && defined(ISOLATED_HIL)
#error Invalid profile
#endif
#if defined(RANGE_TEST)
    const unsigned divider = 3;
#else
    const unsigned divider = 4;
#endif
    SPI1->CR1 = SPI_CR1_SSM | SPI_CR1_SSI | SPI_CR1_MSTR | (divider << SPI_CR1_BR_Pos) | SPI_CR1_SPE;
    ADC12_COMMON->CCR = ADC_CCR_CKMODE_0;
    ADC1->CR = ADC_CR_ADVREGEN;
    delay(50);
    ADC1->CR |= ADC_CR_ADCAL;
    waitbit(&ADC1->CR, ADC_CR_ADCAL, false);
    delay(5);
    ADC1->SMPR1 = 0x7ff8;
    ADC1->CR |= ADC_CR_ADEN;
    waitbit(&ADC1->ISR, ADC_ISR_ADRDY, true);
    FDCAN1->CCCR &= ~FDCAN_CCCR_CSR;
    waitbit(&FDCAN1->CCCR, FDCAN_CCCR_CSA, false);
    FDCAN1->CCCR |= FDCAN_CCCR_INIT;
    waitbit(&FDCAN1->CCCR, FDCAN_CCCR_INIT, true);
    FDCAN1->CCCR |= FDCAN_CCCR_CCE;
    FDCAN1->CCCR |= FDCAN_CCCR_BRSE | FDCAN_CCCR_FDOE | FDCAN_CCCR_DAR;
    FDCAN1->NBTP = (3u << 25) | (24u << 8) | 5;
    FDCAN1->DBTP = (4u << 8) | (1u << 4) | 1;
    FDCAN1->RXGFC = 3u | (2u << 2) | (2u << 4) | (1u << 16);
    *(volatile uint32_t *)SRAMCAN_BASE = (2u << 30) | (1u << 27) | (0x310u << 16) | 0x7ff;
    FDCAN1->CCCR &= ~FDCAN_CCCR_INIT;
    waitbit(&FDCAN1->CCCR, FDCAN_CCCR_INIT, false);
}

static void local(Sample *s) {
    int x[4];
    for (int i = 0; i < 4; ++i) {
        ADC1->SQR1 = (i + 1) << ADC_SQR1_SQ1_Pos;
        ADC1->CR |= ADC_CR_ADSTART;
        waitbit(&ADC1->ISR, ADC_ISR_EOC, true);
        x[i] = ADC1->DR;
    }
    if (x[0] < 30 || x[1] < 30 || x[0] > 4065 || x[1] > 4065) s->diag = ADC;
    s->ma = (x[0] - x[1]) * 330000 / 33579;
    s->ma *= 10;
    s->bus = x[2] * 82500 / 4095;
    s->pack = x[3] * 82500 / 4095;
    s->hvil = GPIOC->IDR & 8;
    s->fb = GPIOB->IDR >> 10 & 7;
}

static uint8_t exchange(uint8_t value) {
    waitbit(&SPI1->SR, SPI_SR_TXE, true);
    *(volatile uint8_t *)&SPI1->DR = value;
    waitbit(&SPI1->SR, SPI_SR_RXNE, true);
    return *(volatile uint8_t *)&SPI1->DR;
}

static void select_chip(bool low) {
    waitbit(&SPI1->SR, SPI_SR_BSY, false);
    if (!low) delay(2);
    GPIOA->BSRR = low ? 16u << 16 : 16u;
    delay(5);
}

static bool transfer(unsigned op, uint8_t *data, bool write) {
    uint8_t h[] = {op >> 8, op};
    uint16_t p = pec(h, 2);
    select_chip(true);
    exchange(h[0]);
    exchange(h[1]);
    exchange(p >> 8);
    exchange(p);
    bool ok = true;
    if (data) {
        for (int i = 0; i < 6; ++i) {
            uint8_t value = exchange(write ? data[i] : 255);
            if (!write) data[i] = value;
        }
        p = pec(data, 6);
        unsigned got = exchange(write ? p >> 8 : 255);
        got = got * 256 + exchange(write ? p : 255);
        ok = write || got == p;
    }
    select_chip(false);
    return ok;
}

static bool configure(unsigned donor) {
    uint8_t a[6], b[6], r[6];
    config(a, b, donor);
    transfer(1, a, true);
    transfer(0x24, b, true);
    if (!transfer(2, r, false) || r[4] != a[4] || (r[5] & 15) != a[5]) return false;
    return transfer(0x26, r, false) && (r[0] & 240) == (b[0] & 240) && !(r[1] & 3);
}

static bool scan(unsigned op, unsigned repetitions, uint16_t *out) {
    static const uint8_t reg[] = {4, 6, 8, 10, 9, 11};
    while (repetitions--) {
        transfer(op, 0, false);
        delay(5000);
        select_chip(true);
        select_chip(false);
        delay(30);
    }
    for (int j = 0; j < 6; ++j) {
        uint8_t d[6];
        if (!transfer(reg[j], d, false)) return false;
        for (int i = 0; i < 3; ++i)
            out[j * 3 + i] = d[2 * i] | d[2 * i + 1] << 8;
    }
    return true;
}

static enum fault monitor(Sample *s, bool test) {
    select_chip(true);
    delay(400);
    select_chip(false);
    delay(400);
    if (!configure(0)) return CONFIG;
    if (test) {
        delay(10000);
        select_chip(true);
        select_chip(false);
        delay(30);
    }
    uint16_t aux[12];
    static const unsigned regs[] = {12, 14, 13, 15};
    transfer(0x560, 0, false);
    delay(6000);
    select_chip(true);
    select_chip(false);
    delay(30);
    for (int j = 0; j < 4; ++j) {
        uint8_t d[6];
        if (!transfer(regs[j], d, false)) return COMM;
        for (int i = 0; i < 3; ++i) aux[3*j+i] = d[2*i] | d[2*i+1] << 8;
    }
    temperatures(s, aux);
    if (test) {
        uint16_t up[18], dn[18];
        if (!scan(0x368, 3, up) || !scan(0x328, 3, dn)) return COMM;
        if (!wires(up, dn)) return WIRE;
    }
    return scan(0x360, 1, s->cell) ? OK : COMM;
}

static void bus(Control *c, Sample *s, unsigned now) {
    if ((FDCAN1->PSR & FDCAN_PSR_BO) || (FDCAN1->IR & FDCAN_IR_RF0L)) s->diag = CAN;
    for (int i = 0; i < 3; ++i) {
        unsigned status = FDCAN1->RXF0S;
        if (!(status & FDCAN_RXF0S_F0FL)) break;
        unsigned slot = status >> 8 & 3;
        volatile uint32_t *rx = (volatile uint32_t *)(SRAMCAN_BASE + 176 + 72 * slot);
        if (!receive(c, now, rx[0] & 0x7fffffff, rx[1], rx[2], rx[3])) s->diag = CAN;
        FDCAN1->RXF0A = slot;
    }
}

static void report(Control *c, Sample *s) {
    unsigned status = FDCAN1->TXFQS;
    if (status & FDCAN_TXFQS_TFQF) return;
    unsigned slot = status >> 16 & 3;
    volatile uint32_t *tx = (volatile uint32_t *)(SRAMCAN_BASE + 632 + 72 * slot);
    tx[0] = 0x311u << 18;
    tx[1] = 0x003e0000;
    tx[2] = c->phase | (c->fault << 8) | (s->diag << 16) | ((unsigned)!released << 31);
    tx[3] = s->ma;
    tx[4] = s->bus;
    tx[5] = s->pack;
    for (int i = 0; i < 8; ++i)
        tx[6 + i] = s->cell[2 * i] | (uint32_t)s->cell[2 * i + 1] << 16;
    __DMB();
    FDCAN1->TXBAR = 1u << slot;
}

static bool clear_to_pulse(void) {
    return (GPIOC->IDR & 8) && !(GPIOB->IDR & (7u << 10));
}

void _start(void) {
    __disable_irq();
    init();
    Control c = {0};
    uint32_t prev = cycles(), tick = 0, fraction = 0;
    for (unsigned count = 0;; ++count) {
        Sample s = {0};
        s.diag = monitor(&s, count % 100 == 0);
        local(&s);
        unsigned end = cycles();
        unsigned delta = end - prev;
        prev = end;
        fraction += delta;
        tick += fraction / 16000;
        fraction %= 16000;
        bus(&c, &s, tick);
        if (delta >= 1600000) s.diag = DEADLINE;
        coils(step(&c, &s, tick));
        unsigned donor = donor_request(&c, &s, tick);
        if (released && donor && !exercise((PulseIO){configure, delay, clear_to_pulse}, donor)) {
            c.phase = FAIL;
            c.fault = CONFIG;
            coils(0);
        }
        if (count % 5 == 0) report(&c, &s);
    }
}

__attribute__((section(".vector"), used))
void (*const vectors[16])(void) = {
    (void (*)(void))0x20018000, _start, halt, halt, halt, halt, halt, halt,
    halt, halt, halt, halt, halt, halt, halt, halt
};
