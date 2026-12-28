ROOT := $(CURDIR)
BLOOD_BIN ?= blood-0.0.25
BLOOD_DB := $(ROOT)/.blood/db
BLOOD_ENV = BLOOD_DB="$(BLOOD_DB)" BLOOD_OBJ_CACHE=off BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN=local HOME="$(ROOT)/.blood/home" TMPDIR="$(ROOT)/.blood/tmp"

.PHONY: all build dev release check lint test oracle corpus judge bench ci clean report

all: build

build: dev release

dev:
	@scripts/build.sh dev

release:
	@scripts/build.sh release

check:
	@mkdir -p "$(ROOT)/.blood/db" "$(ROOT)/.blood/home" "$(ROOT)/.blood/tmp"
	@env -u BLOOD_PKG_CACHE -u BLOOD_CACHE_DIR -u XDG_CACHE_HOME $(BLOOD_ENV) "$(BLOOD_BIN)" --db "$(BLOOD_DB)" --frozen check

lint:
	@mkdir -p "$(ROOT)/.blood/db" "$(ROOT)/.blood/home" "$(ROOT)/.blood/tmp"
	@env -u BLOOD_PKG_CACHE -u BLOOD_CACHE_DIR -u XDG_CACHE_HOME $(BLOOD_ENV) "$(BLOOD_BIN)" --db "$(BLOOD_DB)" --frozen lint

test:
	@mkdir -p "$(ROOT)/.blood/db" "$(ROOT)/.blood/home" "$(ROOT)/.blood/tmp"
	@env -u BLOOD_PKG_CACHE -u BLOOD_CACHE_DIR -u XDG_CACHE_HOME $(BLOOD_ENV) "$(BLOOD_BIN)" --db "$(BLOOD_DB)" --frozen test

oracle:
	@scripts/record_oracle.sh verify

corpus:
	@scripts/record_corpus.sh verify

judge:
	@python3 scripts/parity_judge.py selftest

bench:
	@python3 scripts/bench_gate.py validate

ci:
	@scripts/ci.sh

report:
	@cat build/p0/ci-report.json

clean:
	@rm -rf "$(ROOT)/build" "$(ROOT)/.blood"
