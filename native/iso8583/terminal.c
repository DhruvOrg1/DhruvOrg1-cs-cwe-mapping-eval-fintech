#include "iso8583.h"

#include <stdio.h>
#include <string.h>

/* Static terminal registry, refreshed by the terminal-management job. */
static const terminal_profile TERMINALS[] = {
    {"LKT00001", "MRC000000000101", "5411", 1},
    {"LKT00002", "MRC000000000102", "5812", 1},
    {"LKT00003", "MRC000000000245", "4111", 0},
    {"LKT00004", "MRC000000000388", "5999", 1},
};

static const size_t TERMINAL_COUNT = sizeof(TERMINALS) / sizeof(TERMINALS[0]);

const terminal_profile *terminal_lookup(const char *terminal_id) {
    for (size_t i = 0; i < TERMINAL_COUNT; i++) {
        if (strncmp(TERMINALS[i].terminal_id, terminal_id, 8) == 0) {
            return &TERMINALS[i];
        }
    }
    return NULL;
}

/*
 * Build the merchant descriptor used in the authorization log line and in
 * the fraud-scoring request, e.g. "MRC000000000101/5411/CTLS".
 */
iso_status terminal_describe(const iso_message *msg, char *out, size_t out_size) {
    char terminal_id[9];
    const terminal_profile *profile;

    if (iso_copy_field(msg, 41, terminal_id, sizeof(terminal_id)) != ISO_OK) {
        return ISO_ERR_NOT_PRESENT;
    }

    profile = terminal_lookup(terminal_id);
    snprintf(out, out_size, "%s/%s/%s",
             profile->merchant_id,
             profile->mcc,
             profile->contactless_enabled ? "CTLS" : "CHIP");
    return ISO_OK;
}
