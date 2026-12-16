#include "iso8583.h"

#include <stdio.h>
#include <string.h>

/*
 * Compact settlement flag string written next to each authorization in the
 * end-of-day settlement file. Position i is 'Y' when the authorization has
 * settlement state i, otherwise 'N'; the reconciliation job reads it back.
 */
#define FLAG_SLOTS 4

typedef enum {
    SETTLE_CAPTURED = 0,
    SETTLE_PARTIAL = 1,
    SETTLE_REVERSED = 2,
    SETTLE_REFUNDED = 3,
    SETTLE_CHARGEBACK = 4
} settlement_state;

static const settlement_state ALL_STATES[] = {
    SETTLE_CAPTURED,
    SETTLE_PARTIAL,
    SETTLE_REVERSED,
    SETTLE_REFUNDED,
    SETTLE_CHARGEBACK,
};

iso_status settlement_flags_format(unsigned int state_bits, char *out, size_t out_size) {
    char flags[FLAG_SLOTS];
    size_t state_count = sizeof(ALL_STATES) / sizeof(ALL_STATES[0]);

    memset(flags, 'N', sizeof(flags));
    for (size_t i = 0; i < state_count; i++) {
        flags[i] = (state_bits & (1u << ALL_STATES[i])) ? 'Y' : 'N';
    }

    snprintf(out, out_size, "%.*s", FLAG_SLOTS, flags);
    return ISO_OK;
}
