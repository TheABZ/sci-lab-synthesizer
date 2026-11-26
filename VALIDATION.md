# Validation record

Validated on 26 November 2026 using Python 3.12.14.

| Check | Result |
| --- | --- |
| `python -m pytest -q` | 48 passed |
| `python -m compileall -q src` | Passed |
| `python -m pip check` | No broken requirements |
| Compound Pendulum, offline, seed 42, three trials | All eight output files generated |
| Online-mode smoke test with unavailable services | All providers fell back; complete report generated |
| Beer–Lambert custom model CLI | Complete output generated |
| Sample graph | Visually inspected; raw response, fitted coordinates and residuals present |
| Word export | Opened with python-docx; tables and embedded image verified |
| MATLAB export | Structure and full-precision arrays verified by tests |

The suite verifies all nine built-in variants against their ideal analytical
values, gravity error over 100 seeds for each default pendulum, noise rounding,
sample standard errors, covariance, unsafe/invalid expression rejection,
custom chemistry models, provider failures, offline network isolation, CLI
compatibility and overwrite protection.

The runtime emitted one deprecation warning from its unrelated auto-loaded
AnyIO pytest plugin; no project test failed. Python 3.10/3.13 execution is
configured in CI but was not run locally. MATLAB and Octave were unavailable;
no native MATLAB execution is claimed. Word output was structurally validated,
not rendered through Microsoft Word. Live API retrieval could not be confirmed
from this restricted network; successful provider response handling is tested
with fixtures, and an actual failed-network run confirmed fallback behavior.
