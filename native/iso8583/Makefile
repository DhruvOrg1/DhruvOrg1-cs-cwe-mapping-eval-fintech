CC ?= cc
CFLAGS ?= -std=c11 -O2 -Wall -Wextra -Werror -fPIC -D_FORTIFY_SOURCE=2 -fstack-protector-strong
SOURCES := $(wildcard *.c)
OBJECTS := $(SOURCES:.c=.o)

libiso8583.so: $(OBJECTS)
	$(CC) -shared -o $@ $^

%.o: %.c iso8583.h
	$(CC) $(CFLAGS) -c $< -o $@

clean:
	rm -f $(OBJECTS) libiso8583.so

.PHONY: clean
