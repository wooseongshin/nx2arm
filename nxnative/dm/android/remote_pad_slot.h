// A LAN controller is bound to its pairing link. Never evict a physical controller.
#pragma once
#include "pad_slots.h"

static inline int remote_claim_at(int slot, pad_slots *s, const void *owner) {
    if ((unsigned)slot >= 2 || !owner) return 0;
    int p = pad_slot_of(s, owner);
    if (p >= 0) return p == slot;
    if (s->owner[slot]) return 0;
    s->owner[slot] = owner;
    snprintf(s->last[slot], sizeof s->last[slot], "%s", "LAN remote");
    return 1;
}

static inline int remote_release_at(int slot, pad_slots *s, const void *owner) {
    if ((unsigned)slot >= 2 || !owner || s->owner[slot] != owner) return 0;
    s->owner[slot] = NULL;
    s->last[slot][0] = 0;
    return 1;
}

static inline int remote_pad_claim(pad_slots *s, const void *owner) { return remote_claim_at(1, s, owner); }
static inline int remote_pad_release(pad_slots *s, const void *owner) { return remote_release_at(1, s, owner); }
