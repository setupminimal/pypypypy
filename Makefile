
run: main
	rm -rf build
	./targetpypypypy-c basic.py
	cd build; pypy ../pypy/rpython/bin/rpython --opt=2 targetspecialized
	cd build; ./specialized

main: pypy/README.rst targetpypypypy.py
	pypy pypy/rpython/bin/rpython --opt=2 targetpypypypy

pypy/README.rst:
	hg clone "https://foss.heptapod.net/pypy/pypy"
# This can be updated to any passing version from
# https://buildbot.pypy.org/summary?branch=%3Ctrunk%3E
	cd pypy; hg up -r 62eb0d5c7794


build-pypy:
	cd pypy/pypy/goal; pypy ../../rpython/bin/rpython --opt=jit


clean:
	rm -rf build
	rm targetpypypypy-c
	rm *.pyc
