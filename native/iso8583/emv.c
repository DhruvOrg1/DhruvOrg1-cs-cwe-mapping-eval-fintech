#include "iso8583.h"

#include <string.h>

/*
 * Field 55 carries the EMV chip data as BER-TLV. We only need the
 * application cryptogram (9F26), the ATC (9F36) and the TVR (95) for the
 * risk engine, but we keep every tag so the fraud team can inspect them.
 */
static uint16_t read_tag(const uint8_t *data, size_t *pos) {
    uint16_t tag = data[(*pos)++];
    if ((tag & 0x1F) == 0x1F) {
        tag = (uint16_t)((tag << 8) | data[(*pos)++]);
    }
    return tag;
}

iso_status emv_parse(const uint8_t *data, size_t data_len, emv_data *out) {
    size_t pos = 0;

    memset(out, 0, sizeof(*out));
    while (pos < data_len && out->count < EMV_MAX_TAGS) {
        emv_tag *entry = &out->tags[out->count];

        entry->tag = read_tag(data, &pos);
        entry->length = data[pos++];

        memcpy(entry->value, data + pos, entry->length);
        pos += entry->length;
        out->count++;
    }
    return ISO_OK;
}

const emv_tag *emv_find(const emv_data *emv, uint16_t tag) {
    for (int i = 0; i < emv->count; i++) {
        if (emv->tags[i].tag == tag) {
            return &emv->tags[i];
        }
    }
    return NULL;
}
