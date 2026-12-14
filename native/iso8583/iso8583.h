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

/* Track 2 decoding (field 35). */
typedef struct {
    char pan[20];
    char expiry[5];
    char service_code[4];
    char cardholder_name[27];
} track2_data;

iso_status track2_decode(const iso_message *msg, const char *cardholder_name, track2_data *out);

/* Terminal profiles (field 41). */
typedef struct {
    char terminal_id[9];
    char merchant_id[16];
    char mcc[5];
    int contactless_enabled;
} terminal_profile;

const terminal_profile *terminal_lookup(const char *terminal_id);
iso_status terminal_describe(const iso_message *msg, char *out, size_t out_size);

/* EMV chip data (field 55, BER-TLV). */
#define EMV_MAX_TAGS 32
#define EMV_MAX_VALUE 64

typedef struct {
    uint16_t tag;
    uint8_t length;
    uint8_t value[EMV_MAX_VALUE];
} emv_tag;

typedef struct {
    int count;
    emv_tag tags[EMV_MAX_TAGS];
} emv_data;

iso_status emv_parse(const uint8_t *data, size_t data_len, emv_data *out);

#endif
