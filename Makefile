all: compyle specializer

compyle: compyle.py
	pypy compyle.py compyle.py

specializer: compyle
	./compyle specializer.py

makecompiler: compyle makecompiler.py
	./compyle makecompiler.py

test: compyle specializer makecompiler
	./compyle basic.py
	./basic
	./makecompiler cat
	./compiled 'this should be echoed'
	./specializer ./interpreters/forth.py
	./forth ./interpreters/cat.forth
	./cat 'this should be echoed'

clean:
	rm -f compyle specializer basic makecompiler compiled compiled.py
	rm -f targettmp.py *.pyc pypy.zip
