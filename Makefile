# Build and test the Sundanese dictionary.
#
#   make build   regenerate su_ID.dic from data/lexicon.tsv
#   make test    validate structure and run regression checks
#   make oxt     build dist/KamusBasaSunda-<version>.oxt
#   make clean   remove build artifacts

VERSION := 2.1.2
BUILD_DIR := build/oxt
DIST_DIR := dist
OXT := $(DIST_DIR)/KamusBasaSunda-$(VERSION).oxt

.PHONY: all import build test oxt clean

all: build test

import:
	python3 scripts/import_sources.py

build:
	python3 scripts/build_dic.py

test:
	python3 scripts/check_dict.py

oxt: build
	rm -rf $(BUILD_DIR)
	mkdir -p $(BUILD_DIR)/META-INF $(DIST_DIR)
	cp su_ID.aff su_ID.dic hyph_su_ID.dic dictionaries.xcu description.xml bendera.jpg LICENSE NOTICE.md README.md $(BUILD_DIR)/
	cp -r info $(BUILD_DIR)/
	cp -r LICENSES $(BUILD_DIR)/
	cp META-INF/manifest.xml $(BUILD_DIR)/META-INF/
	cd $(BUILD_DIR) && zip -q -r ../../$(OXT) .
	@echo "built $(OXT)"

clean:
	rm -rf build dist
