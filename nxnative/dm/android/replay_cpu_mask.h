// Replay affinity policy: the S24's Exynos 2400 has one X4, unlike SoCs with two prime cores.
// Adaptive pinning keeps the replay eligible for all performance cores on single-prime SoCs,
// rather than making it compete with the game's busiest thread on one CPU.
#pragma once
#include <stdint.h>

static inline uint32_t replay_cpu_mask(const long *mhz, int n, int which) {
    long top = 0, low = 0; int primes = 0;
    if (n <= 0 || n > 32) return 0;
    for (int i = 0; i < n; ++i) {
        long v = mhz[i];
        if (v > top) { top = v; primes = 1; } else if (v == top && v > 0) ++primes;
        if (v > 0 && (!low || v < low)) low = v;
    }
    if (which && (!top || top == low)) return 0;
    uint32_t mask = 0;
    for (int i = 0; i < n; ++i) {
        if (which == 0 || ((which == 1 || (which == 3 && primes > 1)) ? mhz[i] == top : mhz[i] > low))
            mask |= UINT32_C(1) << i;
    }
    return mask;
}
