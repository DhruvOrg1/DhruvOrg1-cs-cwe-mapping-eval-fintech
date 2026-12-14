# ISO 8583 adapter (native)

A small C library used by the card switch adapter to decode authorization
messages from the scheme gateway at line rate. Python calls it through
`ctypes`.

Rules for this directory:

- Never trust a length that came from the wire. Check it against both the
  field's maximum and the bytes left in the buffer.
- Fields point into the caller's buffer; copy them out with `iso_copy_field`,
  which always NUL-terminates and refuses to truncate.
- Build with `make`. Warnings are errors.
