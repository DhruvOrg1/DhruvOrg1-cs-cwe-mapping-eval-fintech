/*
 * Minimal ISO 8583 (1987) authorization message parser used by the card
 * switch adapter. Only the fields Larkspur needs are decoded.
 */
#ifndef LARKSPUR_ISO8583_H
#define LARKSPUR_ISO8583_H

#include <stddef.h>
#include <stdint.h>

#define ISO_MTI_LEN 4
#define ISO_BITMAP_LEN 8
#define ISO_MAX_FIELD 64
#define ISO_MAX_FIELD_LEN 999

typedef enum {
    ISO_OK = 0,
    ISO_ERR_TRUNCATED = -1,
    ISO_ERR_TOO_LONG = -2,
    ISO_ERR_BAD_FORMAT = -3,
    ISO_ERR_UNSUPPORTED = -4,
    ISO_ERR_NOT_PRESENT = -5
} iso_status;

typedef struct {
    int present;
    size_t length;
    const uint8_t *data; /* points into the caller's message buffer */
} iso_field;

typedef struct {
    char mti[ISO_MTI_LEN + 1];
    uint8_t bitmap[ISO_BITMAP_LEN];
    iso_field fields[ISO_MAX_FIELD + 1];
} iso_message;

iso_status iso_parse(const uint8_t *buf, size_t buf_len, iso_message *out);
iso_status iso_copy_field(const iso_message *msg, int field, char *dst, size_t dst_size);

#endif
