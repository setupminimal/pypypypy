
pypypypy: pypy/README.rst targetpypypypy.py
	pypy pypy/rpython/bin/rpython --opt=2 targetpypypypy
	pypy makezip.py
	chmod +x pypypypy

test: pypypypy
	./pypypypy basic.py
	./specialized

pypy/README.rst:
	hg clone "https://foss.heptapod.net/pypy/pypy"
# This can be updated to any passing version from
# https://buildbot.pypy.org/summary?branch=%3Ctrunk%3E
	cd pypy; hg up -r 62eb0d5c7794

clean:
	rm targetpypypypy-c || true
	rm pypy.zip || true
	rm specialized || true
	rm pypypypy || true
	rm *.pyc || true
