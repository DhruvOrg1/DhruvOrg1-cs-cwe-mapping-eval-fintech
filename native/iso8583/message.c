#include "iso8583.h"

#include <ctype.h>
#include <string.h>

/* Field formats for the subset we decode: fixed length, or LLVAR/LLLVAR. */
typedef struct {
    int fixed_len; /* > 0 for fixed length fields */
    int len_digits; /* 2 for LLVAR, 3 for LLLVAR */
    int max_len;
} field_spec;

static const field_spec SPECS[ISO_MAX_FIELD + 1] = {
    [2] = {0, 2, 19},   /* PAN */
    [3] = {6, 0, 6},    /* processing code */
    [4] = {12, 0, 12},  /* amount */
    [7] = {10, 0, 10},  /* transmission date/time */
    [11] = {6, 0, 6},   /* STAN */
    [35] = {0, 2, 37},  /* track 2 */
    [37] = {12, 0, 12}, /* RRN */
    [41] = {8, 0, 8},   /* terminal id */
    [49] = {3, 0, 3},   /* currency */
};

static int bit_is_set(const uint8_t *bitmap, int field) {
    int index = field - 1;
    return (bitmap[index / 8] >> (7 - index % 8)) & 1;
}

static iso_status read_length(const uint8_t *p, size_t remaining, int digits, size_t *out_len) {
    size_t value = 0;
    if ((size_t)digits > remaining) {
        return ISO_ERR_TRUNCATED;
    }
    for (int i = 0; i < digits; i++) {
        if (!isdigit(p[i])) {
            return ISO_ERR_BAD_FORMAT;
        }
        value = value * 10 + (size_t)(p[i] - '0');
    }
    *out_len = value;
    return ISO_OK;
}

iso_status iso_parse(const uint8_t *buf, size_t buf_len, iso_message *out) {
    size_t pos = 0;
    memset(out, 0, sizeof(*out));

    if (buf_len < ISO_MTI_LEN + ISO_BITMAP_LEN) {
        return ISO_ERR_TRUNCATED;
    }
    memcpy(out->mti, buf, ISO_MTI_LEN);
    out->mti[ISO_MTI_LEN] = '\0';
    pos += ISO_MTI_LEN;
    memcpy(out->bitmap, buf + pos, ISO_BITMAP_LEN);
    pos += ISO_BITMAP_LEN;

    for (int field = 2; field <= ISO_MAX_FIELD; field++) {
        if (!bit_is_set(out->bitmap, field)) {
            continue;
        }
        const field_spec *spec = &SPECS[field];
        size_t length;
        if (spec->fixed_len > 0) {
            length = (size_t)spec->fixed_len;
        } else if (spec->len_digits > 0) {
            iso_status status = read_length(buf + pos, buf_len - pos, spec->len_digits, &length);
            if (status != ISO_OK) {
                return status;
            }
            pos += (size_t)spec->len_digits;
            if (length > (size_t)spec->max_len) {
                return ISO_ERR_TOO_LONG;
            }
        } else {
            return ISO_ERR_UNSUPPORTED;
        }
        if (length > buf_len - pos) {
            return ISO_ERR_TRUNCATED;
        }
        out->fields[field].present = 1;
        out->fields[field].length = length;
        out->fields[field].data = buf + pos;
        pos += length;
    }
    return ISO_OK;
}

iso_status iso_copy_field(const iso_message *msg, int field, char *dst, size_t dst_size) {
    if (field < 2 || field > ISO_MAX_FIELD || dst == NULL || dst_size == 0) {
        return ISO_ERR_BAD_FORMAT;
    }
    const iso_field *f = &msg->fields[field];
    if (!f->present) {
        return ISO_ERR_NOT_PRESENT;
    }
    if (f->length >= dst_size) {
        return ISO_ERR_TOO_LONG;
    }
    memcpy(dst, f->data, f->length);
    dst[f->length] = '\0';
    return ISO_OK;
}
