ROOT := $(CURDIR)

BUILD_DIR := build
CHECK := test/check_output.sh

# compyle.py isolates its own scratch files per invocation (see its use of
# tempfile), so all artifacts can safely share this one build directory,
# including under `make -j`.

.PHONY: all test test-basic test-makecompiler test-specializer clean

$(BUILD_DIR)/.dir:
	mkdir -p $(BUILD_DIR)
	touch $@

$(BUILD_DIR)/pypy: | $(BUILD_DIR)/.dir
	ln -sfn $(ROOT)/pypy $@

$(BUILD_DIR)/interpreters: | $(BUILD_DIR)/.dir
	ln -sfn $(ROOT)/interpreters $@

# Every binary compyle produces looks for its stdlib by walking up from its
# own directory (see pypy/pypy/module/sys/initpath.py:find_stdlib), so it
# needs lib-python/lib_pypy as siblings, not just reachable via the
# build/pypy symlink one level down. Without these, each binary falls back
# to its compiled-in sys.path and prints a "Library path not found" warning
# to stderr, which breaks the exact-output comparisons in test/.
$(BUILD_DIR)/lib-python: | $(BUILD_DIR)/.dir
	ln -sfn $(ROOT)/pypy/lib-python $@

$(BUILD_DIR)/lib_pypy: | $(BUILD_DIR)/.dir
	ln -sfn $(ROOT)/pypy/lib_pypy $@

# compyle.py must be physically present here (not just passed as a CLI
# argument), because the *compiled* specializer/forth binaries do
# `import compyle` at runtime, which resolves against the process's cwd.
# basic.py/specializer.py/makecompiler.py have no such runtime requirement,
# so they're just passed to ./compyle by absolute path.
$(BUILD_DIR)/compyle.py: compyle.py | $(BUILD_DIR)/.dir
	ln -sfn $(ROOT)/compyle.py $@

all: $(BUILD_DIR)/compyle $(BUILD_DIR)/specializer $(BUILD_DIR)/makecompiler

$(BUILD_DIR)/compyle: $(BUILD_DIR)/compyle.py $(BUILD_DIR)/pypy | $(BUILD_DIR)/lib-python $(BUILD_DIR)/lib_pypy
	cd $(BUILD_DIR) && pypy compyle.py compyle.py

$(BUILD_DIR)/specializer: $(BUILD_DIR)/compyle specializer.py
	cd $(BUILD_DIR) && ./compyle $(ROOT)/specializer.py

$(BUILD_DIR)/makecompiler: $(BUILD_DIR)/compyle makecompiler.py
	cd $(BUILD_DIR) && ./compyle $(ROOT)/makecompiler.py

$(BUILD_DIR)/basic: $(BUILD_DIR)/compyle basic.py
	cd $(BUILD_DIR) && ./compyle $(ROOT)/basic.py

$(BUILD_DIR)/compiled: $(BUILD_DIR)/makecompiler $(BUILD_DIR)/interpreters
	cd $(BUILD_DIR) && ./makecompiler cat

$(BUILD_DIR)/forth: $(BUILD_DIR)/specializer $(BUILD_DIR)/interpreters
	cd $(BUILD_DIR) && ./specializer ./interpreters/forth.py

$(BUILD_DIR)/cat: $(BUILD_DIR)/forth
	cd $(BUILD_DIR) && ./forth ./interpreters/cat.forth

test-basic: $(BUILD_DIR)/basic
	@$(CHECK) basic "$$(printf '\n\nFoo\n5')" \
		sh -c 'cd $(BUILD_DIR) && ./basic'

test-makecompiler: $(BUILD_DIR)/compiled
	@$(CHECK) makecompiler "makecompiler chain echo" \
		sh -c 'cd $(BUILD_DIR) && ./compiled "makecompiler chain echo"'

test-specializer: $(BUILD_DIR)/cat
	@$(CHECK) specializer "specializer chain echo" \
		sh -c 'cd $(BUILD_DIR) && ./cat "specializer chain echo"'

test:
	@$(MAKE) --no-print-directory test-basic test-makecompiler test-specializer

clean:
	rm -rf $(BUILD_DIR)
