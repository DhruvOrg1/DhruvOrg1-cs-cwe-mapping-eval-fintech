#include "iso8583.h"

#include <string.h>

/*
 * Track 2 equivalent data: PAN '=' YYMM service-code discretionary-data.
 * The cardholder name is not on track 2; the card switch passes it to us
 * separately from the authorization request.
 */
iso_status track2_decode(const iso_message *msg, const char *cardholder_name, track2_data *out) {
    char track[ISO_MAX_FIELD_LEN + 1];
    char *separator;

    memset(out, 0, sizeof(*out));
    if (iso_copy_field(msg, 35, track, sizeof(track)) != ISO_OK) {
        return ISO_ERR_NOT_PRESENT;
    }

    separator = strchr(track, '=');
    if (separator == NULL) {
        separator = strchr(track, 'D');
    }
    if (separator == NULL) {
        return ISO_ERR_BAD_FORMAT;
    }
    *separator = '\0';

    strcpy(out->pan, track);
    strncpy(out->expiry, separator + 1, 4);
    out->expiry[4] = '\0';
    strncpy(out->service_code, separator + 5, 3);
    out->service_code[3] = '\0';

    strcpy(out->cardholder_name, cardholder_name);
    return ISO_OK;
}
