===============
PyBCJ ChangeLog
===============

All notable changes to this project will be documented in this file.

`Unreleased`_
=============

Added
-----
- Decoders have a ``flush()`` method, like the encoders and the pure-Python implementation.
- Add support for Python 3.15

Fixed
-----
- Use-after-free and double free when ``flush()`` is called twice, or ``encode()``/``decode()``
  is called after ``flush()``: the working buffer was freed but its pointer was kept.
- Memory leak: the working buffer was never freed when an encoder/decoder was deallocated.
- Free of the working buffer on a failed output allocation, which left a dangling pointer.
- Overlapping ``memcpy`` when reusing the working buffer.
- IA64 decoder lost 5 to 15 trailing bytes (``readAhead`` was 4 instead of 16).
- Decoders passed the last instruction through unconverted when it was split across
  ``decode()`` calls (end-of-stream check was off by one).
- Encoders could emit up to 4 unconverted bytes in the middle of the stream around 2 GiB of input.
- Module clear released ``IA64Encoder``/``SparcDecoder`` twice instead of ``IA64Decoder``/``SparcEncoder``.
- Pure-Python fallback: ``IA64Encoder``/``IA64Decoder`` were missing, so importing it always failed.
- Pure-Python fallback: PPC and SPARC filters reset their stream position on every call.
- Pure-Python fallback: x86 filter skipped an opcode at the last position of the buffer.
- Pure-Python fallback: ``flush()`` did not consume the buffer, and the decoder dropped data
  when the stream end arrived in small chunks.
- Decoders converted bytes beyond the declared size together with the end of the stream, which
  could corrupt its last bytes, for example when AES padding follows the data.
- ``test_fuzzer`` fed the whole input on every iteration instead of each chunk.

v1.0.8_
=======

- BCJ decoder supports larger size (>2GB) (#26)
- Update license specification (#25)

v1.0.7_
=======

Added
-----
- Support for python 3.14

Changed
-------
- ci: fix test and release workflows

v1.0.6_
=======

Changed
-------
- ci: release workflows

Added
-----
- ci: add GitHub Actions as trusted publisher for PyPi

Removed
-------
- ci: azure-pipelines


v1.0.3_
=======

Added
-----
- Support python 3.13

Fixed
-----
- Allow build on git export source tree

Removed
-------
- Support for python 3.8


`v1.0.2`_
=========

Added
-----
- Support python 3.12
- Add cibuildwheel config

`v1.0.1`_
=========

Fixed
-----
- Add missing source distribution on pypi (#1)

`v1.0.0`_
=========

Changed
-------
- test: zipping test case data
- Add type hint
- test: use flake8 plugins
  * black, colors, isort, typing
- Drop github workflows
- Move forge to codeberg.org

Fixed
-----
- gitea: issue template

`v0.6.1`_
=========

Changed
-------

- Publish wheels for python 3.11 beta

`v0.6.0`_
=========

Changed
-------

- Change internal package path for extension (#17)
  - Deprecated package path ``bcj.c``. now we have
    ``bcj._bcj`` and ``bcj._bcjfilter`` and user should
    use ``import bcj``

Added
-----

- Add pure python filter for PyPy (#17)
  that is ``bcj._bcjfilter``
- Add more test cases (#17)

`v0.5.3`_
=========

Fixed
-----

- Fix segmentation fault in a proper condition (#16)

Changed
-------

- Update copyright header.

`v0.5.2`_
=========

Fixed
-----

- Fix pyproject.toml: add missing dynamic property(#14)


`v0.5.1`_
=========

Changed
-------

- Update pyproject.toml to add project section(#13)
- Test on msys2/mingw64(#11)


`v0.5.0`_
=========

Fixed
-----

- Failed to filter when multiple encode/decode call.
- Wrong data size when auto flush happened

Added
-----

- Add fuzzer test.

Changed
-------

- Black/PEP8 rules
- Change status to Beta.

`v0.2.0`_
=========

- Add ARM, ARMT, PPC, Sparc and IA64 encoder/decoder.
- Package is now bcj

`v0.1.1`_
=========

- Introduce BCJEncoder and BCJDecoder.

v0.1.0
======

- First import.


.. _Unreleased: https://github.com/miurahr/pybcj/compare/v1.0.8...HEAD
.. _v1.0.8: https://github.com/miurahr/pybcj/compare/v1.0.7...v1.0.8
.. _v1.0.7: https://github.com/miurahr/pybcj/compare/v1.0.6...v1.0.7
.. _v1.0.6: https://github.com/miurahr/pybcj/compare/v1.0.3...v1.0.6
.. _v1.0.3: https://github.com/miurahr/pybcj/compare/v1.0.2...v1.0.3
.. _v1.0.2: https://codeberg.org/miurahr/pybcj/compare/v1.0.1...v1.0.2
.. _v1.0.1: https://codeberg.org/miurahr/pybcj/compare/v1.0.0...v1.0.1
.. _v1.0.0: https://codeberg.org/miurahr/pybcj/compare/v0.6.1...v1.0.0
.. _v0.6.1: https://codeberg.org/miurahr/pybcj/compare/v0.6.0...v0.6.1
.. _v0.6.0: https://codeberg.org/miurahr/pybcj/compare/v0.5.3...v0.6.0
.. _v0.5.3: https://codeberg.org/miurahr/pybcj/compare/v0.5.2...v0.5.3
.. _v0.5.2: https://codeberg.org/miurahr/pybcj/compare/v0.5.1...v0.5.2
.. _v0.5.1: https://codeberg.org/miurahr/pybcj/compare/v0.5.0...v0.5.1
.. _v0.5.0: https://codeberg.org/miurahr/pybcj/compare/v0.2.0...v0.5.0
.. _v0.2.0: https://codeberg.org/miurahr/pybcj/compare/v0.1.1...v0.2.0
.. _v0.1.1: https://codeberg.org/miurahr/pybcj/compare/v0.1.0...v0.1.1
