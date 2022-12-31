
# TODO interpret first meta-usage, incorporate makezip and chmod into pypypypy
pypypypy-stage1: pypy/README.rst targetpypypypy.py
	pypy pypy/rpython/bin/rpython --opt=2 targetpypypypy
	pypy makezip.py pypypypy-stage1 targetpypypypy-c
	chmod +x pypypypy-stage1

pypypypy-stage2: pypypypy-stage1
	./pypypypy-stage1 targetpypypypy.py
	pypy makezip.py pypypypy-stage2 specialized
	chmod +x pypypypy-stage2
	rm specialized

pypypypy-stage3: pypypypy-stage2
	./pypypypy-stage2 targetpypypypy.py
	pypy makezip.py pypypypy-stage3 specialized
	chmod +x pypypypy-stage3
	rm specialized

test: pypypypy-stage2 pypypypy-stage3
	./pypypypy-stage2 basic.py
	./specialized
	diff pypypypy-stage2 pypypypy-stage3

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
