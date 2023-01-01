
# TODO interpret first meta-usage, incorporate makezip and chmod into pypypypy
pypypypy-stage1: pypy/README.rst targetpypypypy.py
	pypy targetpypypypy.py targetpypypypy.py
	mv compiled pypypypy-stage1

pypypypy-stage2: pypypypy-stage1
	./pypypypy-stage1 targetpypypypy.py
	mv compiled pypypypy-stage2

test: pypypypy-stage1 pypypypy-stage2
	./pypypypy-stage2 basic.py
	./compiled
	diff pypypypy-stage1 pypypypy-stage2

pypy/README.rst:
	hg clone "https://foss.heptapod.net/pypy/pypy"
# This can be updated to any passing version from
# https://buildbot.pypy.org/summary?branch=%3Ctrunk%3E
# TODO include patch
	cd pypy; hg up -r 62eb0d5c7794

clean:
	rm targetpypypypy-c || true
	rm pypy.zip || true
	rm specialized || true
	rm pypypypy-stage* || true
	rm *.pyc || true
