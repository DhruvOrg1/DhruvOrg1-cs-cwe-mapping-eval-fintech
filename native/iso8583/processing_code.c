#include "iso8583.h"

#include <stdio.h>

/*
 * Human-readable transaction type for the authorization log and the fraud
 * scoring request. The first two digits of the processing code (field 3)
 * give the transaction type, e.g. "000000" -> purchase.
 */
static const char *const TRANSACTION_TYPES[] = {
    "purchase",
    "cash advance",
    "adjustment",
    "check guarantee",
    "check verification",
    "eurocheque",
    "traveller cheque",
    "letter of credit",
    "giro",
    "goods and services with cash back",
};

iso_status processing_code_describe(const iso_message *msg, char *out, size_t out_size) {
    char code[7];
    iso_status status = iso_copy_field(msg, 3, code, sizeof(code));
    if (status != ISO_OK) {
        return status;
    }

    int type = (code[0] - '0') * 10 + (code[1] - '0');
    const char *label = TRANSACTION_TYPES[type];

    snprintf(out, out_size, "%s (%s)", label, code);
    return ISO_OK;
}
