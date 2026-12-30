// A LAN controller is explicitly P2. Unlike a normal physical controller it must not take the touch player's P1.
#pragma once
#include "pad_slots.h"

static inline int remote_pad_claim(pad_slots *s, const void *owner) {
    if (!owner) return 0;
    int p = pad_slot_of(s, owner);
    if (p >= 0) return p == 1;
    if (s->owner[1]) return 0;
    s->owner[1] = owner;
    snprintf(s->last[1], sizeof s->last[1], "%s", "LAN remote");
    return 1;
}

static inline int remote_pad_release(pad_slots *s, const void *owner) {
    if (!owner || s->owner[1] != owner) return 0;
    s->owner[1] = NULL;
    s->last[1][0] = 0;
    return 1;
}
