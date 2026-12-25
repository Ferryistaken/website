# Build the site. Needs a C compiler, make, and POSIX sh.
CC      ?= cc
CFLAGS  ?= -O2 -std=c99 -Wall -Wno-unused-function -Wno-unused-parameter
CPPFLAGS?= -Imd4c
OUT     ?= out
SRC      = ssg.c md4c/md4c.c md4c/md4c-html.c md4c/entity.c

.PHONY: all clean

all: $(OUT)/index.html

ssg: $(SRC) md4c/md4c.h md4c/md4c-html.h md4c/entity.h
	$(CC) $(CFLAGS) $(CPPFLAGS) -o $@ $(SRC)

$(OUT)/index.html: ssg templates/*.html posts work mail pages assets files
	mkdir -p $(OUT)/.well-known
	rm -rf $(OUT)/assets $(OUT)/files
	cp -a assets $(OUT)/assets
	cp -a files $(OUT)/files
	cp -a robots.txt favicon.ico browserconfig.xml $(OUT)/
	cp -a well-known/brave-rewards-verification.txt $(OUT)/.well-known/
	./ssg $(OUT)

clean:
	rm -rf ssg $(OUT)
