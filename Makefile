
# TODO -- still leaves unzipped pypy lying around
# TODO add '-o' option to pypypypy

# Note: You can also build self-hosted, just by
# running pypypypy targetpypypypy.py
pypypypy: targetpypypypy.py
	pypy targetpypypypy.py targetpypypypy.py
	mv compiled pypypypy

makecompiler: makecompiler.py pypypypy
	./pypypypy makecompiler.py
	mv compiled makecompiler

test: pypypypy makecompiler
	./pypypypy basic.py
	./compiled
	./makecompiler cat
	./compiled 'this should be echoed'

clean:
	rm targetpypypypy-c || true
	rm pypy.zip || true
	rm compiled || true
	rm pypypypy-stage* || true
	rm *.pyc || true
