# Observed release checks

Release: 0.1.0  
Execution environment: Linux, Python 3.12.16, Pillow 13.0.0, fontTools 4.61.1, MCP SDK 1.29.0.  
Renderer: RAQM enabled, FreeType 2.14.3, HarfBuzz 14.5.0, FriBidi 1.0.16.

## Automated tests

Command: `python -m unittest discover -s tests -v`

24 tests passed, including actual stdio MCP subprocess setup, listing six tools, a successful coverage/fit invocation, and rejection of a path traversal outside the allowed root. Font tests use generated synthetic fonts with deliberately different coverage. The optional MCP SDK emitted an upstream Pydantic settings annotation warning; the MCP test passed.

## Real-font demo

Command: `PYTHONPATH=. python examples/demo.py` with Linux DejaVu Sans, Noto Sans Telugu and Noto Sans Arabic.

Seven cases, four pass and three intentionally fail, zero operational errors. Results are intentionally mixed to demonstrate failure detection, not an agent success-rate benchmark.

| Case | Result | Measured output |
|---|---|---|
| English | PASS | 38 px |
| German fixed-size label | FAIL | 38 px, horizontal overflow 231 px |
| German adaptive label | PASS | 22 px, zero overflow |
| Telugu unsupported face | FAIL | 12 missing distinct codepoints |
| Telugu with alternative | PASS | 38 px, zero overflow |
| Arabic | PASS | 29 px, zero overflow |
| Too-small box | FAIL | 24 px floor, horizontal overflow 355 px |

The demo PNG was rendered and inspected. The clipped German text is intentional; passing examples fit the displayed boxes. This does not establish equivalence with a different rendering engine or a native agent host.

## Packaging

Built a wheel with `pip wheel . --no-deps --no-build-isolation`, installed it into a fresh target directory, and verified CLI version and coverage from outside the source tree. CI workflow prepared for Ubuntu / Python 3.10–3.12; only the local 3.12 run was performed here. No GitHub release, PyPI upload, native agent install, or native Windows/macOS test performed.
