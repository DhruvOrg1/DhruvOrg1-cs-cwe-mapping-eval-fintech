#include "iso8583.h"

#include <stdlib.h>
#include <string.h>

/*
 * Running settlement totals per acquiring terminal for the current batch.
 * Terminal ids look like "LKT00001"; the numeric part selects the slot.
 * The batch is flushed to the clearing file at cut-off and then reset.
 */
#define MAX_TERMINAL_SLOTS 16

typedef struct {
    long long amount_minor[MAX_TERMINAL_SLOTS];
    unsigned int count[MAX_TERMINAL_SLOTS];
} batch_totals;

void batch_totals_reset(batch_totals *totals) {
    memset(totals, 0, sizeof(*totals));
}

iso_status batch_totals_add(batch_totals *totals, const iso_message *msg) {
    char terminal_id[9];
    char amount_text[13];
    iso_status status;

    status = iso_copy_field(msg, 41, terminal_id, sizeof(terminal_id));
    if (status != ISO_OK) {
        return status;
    }
    status = iso_copy_field(msg, 4, amount_text, sizeof(amount_text));
    if (status != ISO_OK) {
        return status;
    }

    int slot = atoi(terminal_id + 3);
    long long amount = atoll(amount_text);

    totals->amount_minor[slot] += amount;
    totals->count[slot] += 1;
    return ISO_OK;
}
