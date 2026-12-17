#include "iso8583.h"

#include <stdio.h>
#include <string.h>

/*
 * Retrieval reference number (field 37) as shown to the dispute team and
 * written to the clearing file, e.g. "RRN 261216000123".
 * Field 37 is always exactly 12 characters in our scheme profile.
 */
#define RRN_LEN 12

iso_status retrieval_reference_format(const iso_message *msg, char *out, size_t out_size) {
    char rrn[RRN_LEN];
    const iso_field *field = &msg->fields[37];

    if (!field->present) {
        return ISO_ERR_NOT_PRESENT;
    }
    if (field->length != RRN_LEN) {
        return ISO_ERR_BAD_FORMAT;
    }

    memcpy(rrn, field->data, RRN_LEN);
    rrn[RRN_LEN] = '\0';

    snprintf(out, out_size, "RRN %s", rrn);
    return ISO_OK;
}
