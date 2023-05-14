
# TODO -- still leaves unzipped pypy lying around
# TODO add '-o' option to pypypypy

# Note: You can also build self-hosted, just by
# running pypypypy targetpypypypy.py
pypypypy: pypy/README.rst targetpypypypy.py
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

pypy/README.rst:
	hg clone "https://foss.heptapod.net/pypy/pypy"
# This can be updated to any passing version from
# https://buildbot.pypy.org/summary?branch=%3Ctrunk%3E
	cd pypy; hg up -r 62eb0d5c7794
	cd pypy; hg import --no-commit ../pypy-args.patch

clean:
	rm targetpypypypy-c || true
	rm pypy.zip || true
	rm compiled || true
	rm pypypypy-stage* || true
	rm *.pyc || true
