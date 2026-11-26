# Contributing

Keep models readable enough for a science undergraduate to derive the equations.

1. Add a named experiment/variant in `experiments_catalog.py`, including its
   ideal response, units, fit coordinates, constant formula, reference value,
   apparatus, procedure, assumptions and a trustworthy background source.
2. Use a custom equation first to explore a new model. Keep physical validation
   separate from external search results; never execute downloaded expressions.
3. Add an exact-data test that recovers the known constant, a realistic-noise
   check over several seeds, and a domain/edge-case test.
4. Keep simulation notices and provenance in every export. Do not add features
   that misrepresent generated readings as observations.
5. Run `python -m pytest -q`, generate one example, and inspect the figure and
   report. If changing MATLAB output, run the script in MATLAB when available
   and compare against `analysis.json`.

For bug reports, include Python/dependency versions, the command, experiment,
seed, and error text. Remove credentials and personal paths. Proposals for
weighted fits, full calibration budgets, nonlinear estimation and additional
chemistry models are welcome; document the statistical assumptions.
