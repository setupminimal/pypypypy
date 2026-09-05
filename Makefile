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

# compyle.py must be physically present here (not just passed as a CLI
# argument), because the *compiled* specializer/forth binaries do
# `import compyle` at runtime, which resolves against the process's cwd.
# basic.py/specializer.py/makecompiler.py have no such runtime requirement,
# so they're just passed to ./compyle by absolute path.
$(BUILD_DIR)/compyle.py: compyle.py | $(BUILD_DIR)/.dir
	ln -sfn $(ROOT)/compyle.py $@

all: $(BUILD_DIR)/compyle $(BUILD_DIR)/specializer $(BUILD_DIR)/makecompiler

$(BUILD_DIR)/compyle: $(BUILD_DIR)/compyle.py $(BUILD_DIR)/pypy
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

# The three chains above only ever depend on shared, already-built tools
# (never on each other), so fan out across them concurrently by default.
test:
	@$(MAKE) --no-print-directory -j test-basic test-makecompiler test-specializer

clean:
	rm -rf $(BUILD_DIR)
