# sci-lab-synthesizer

An open-source Python laboratory simulator for undergraduate Physics,
Chemistry and General Science students. Choose an experiment, explore its
variants, generate repeated instrument readings, fit the results, and export
a complete Markdown report, Word report and standalone MATLAB script.

**Every dataset, report and plot is explicitly labelled SIMULATED DATA.**
Use the project to practise experimental design, uncertainty analysis and
scientific programming. Generated readings are not evidence of an experiment
you performed. The noise model is illustrative, not a validated model of a
particular person or instrument.

## Quick start

Install Python **3.10 or newer**. In a terminal, enter the repository folder:

```bash
cd sci-lab-synthesizer
python -m venv .venv
```

Activate the environment:

```bash
# Linux or macOS
source .venv/bin/activate

# Windows PowerShell (use this instead on Windows)
.venv\Scripts\Activate.ps1
```

Install and run:

```bash
python -m pip install -e ".[test]"
python -m sci_lab "Simple Pendulum" --offline
python -m sci_lab generate "Compound Pendulum" --trials 3 --out outputs/
python -m pytest -q
```

Both CLI forms work. Installing the package is required for `python -m sci_lab`
because the source lives in `src/`. A `sci-lab` console command is also installed.
Alternatively, install `requirements.txt` followed by `python -m pip install -e .`.

**Offline use:** Once dependencies are installed, `--offline` makes no network
requests and needs no accounts or API keys. An initial dependency installation
requires internet access or locally available Python wheels. Without `--offline`,
unavailable research services automatically fall back to built-in theory.

## What it produces

Each run creates a folder such as `outputs/compound_pendulum_a_seed42/`:

| File | Contents |
| --- | --- |
| `report.md` | Complete report with a relative link to the graph |
| `report.docx` | Formatted Word report with real tables and an embedded graph |
| `graph.png` | Raw response, linearized fit and residual plots |
| `data.csv` | Full-precision raw trials and processed data |
| `analysis_compound_pendulum.m` | Standalone MATLAB analysis and plotting |
| `analysis.json` | Fit, covariance, uncertainties and percentage error |
| `metadata.json` | Simulation flag, seed, model, units and realized noise bias |
| `research.json` | Theory, source metadata, provider status and demonstration search |

The reports contain Title, Aim, Objectives, Apparatus, Theoretical Background,
Experiment Variants, Methodology, Raw & Processed Data Tables, Embedded Graph,
Error Analysis, Conclusion and Formatted References.

Existing nonempty output folders are protected. Select another `--out` or seed
to create a new run. Keep the Markdown report and `graph.png` together.

## Included sample

The committed [Compound Pendulum example](examples/compound_pendulum_a_seed42/report.md)
was generated offline with seed 42, ten positions and three trials. Its result is
**g = 9.77173 ± 0.03402 m/s²**, a **0.390%** difference from 9.81 m/s².
The uncertainty is one standard regression uncertainty, not a full error budget.

![Simulated compound pendulum data, linear fit and residuals](examples/compound_pendulum_a_seed42/graph.png)

The CSV and report contain the actual sample table. For pendulums, each trial is
the **elapsed time for 20 oscillations**, while Mean and Standard Error are in
**seconds per oscillation**. Dividing the raw readings by 20 reduces the influence
of start/stop timing jitter.

| Measured h (m) | Trial 1 (s/20 cycles) | Trial 2 | Trial 3 | Mean T (s) | SE of T (s) |
| --- | --- | --- | --- | --- | --- |
| 0.080 | 41.87 | 41.74 | 41.93 | 2.092333 | 0.002804 |
| 0.121 | 35.59 | 35.35 | 35.57 | 1.775167 | 0.003844 |
| 0.162 | 32.34 | 32.67 | 32.51 | 1.625333 | 0.004764 |
| 0.204 | 31.00 | 30.91 | 31.25 | 1.552667 | 0.005085 |

## Experiments and variants

```bash
python -m sci_lab "Simple Pendulum" --list-variants
python -m sci_lab "Simple Pendulum" --variant B --offline
python -m sci_lab "Simple Pendulum" --choose-variant --offline
python -m sci_lab "Kater's Pendulum" --variant B --offline
python -m sci_lab "Hooke's Law" --offline
python -m sci_lab "Ohm's Law" --variant B --offline
python -m sci_lab "Focal Length of a Convex Lens" --offline
```

Variant A is always the default; there is no input prompt unless
`--choose-variant` is provided. Use `--variant` in scripts and notebooks.

| Experiment | Variant | Model and analysis |
| --- | --- | --- |
| Simple Pendulum | A: small angle, variable length | T² vs. L; g = 4π²/slope |
| Simple Pendulum | B: amplitude dependence | L = 0.75 m; exact elliptic-integral period; T² vs. K(m)²; g = 16L/slope |
| Simple Pendulum | C: mass independence | Fixed L = 0.75 m; T² vs. mass; check slope against zero |
| Compound Pendulum | A: pivot-distance sweep | hT² vs. h²; g = 4π²/slope; k² = intercept/slope |
| Kater's Pendulum | B: conjugate pivots | h₁h₂ = k² gives equal ideal periods; use the same multi-position linear fit |
| Hooke's Law | A: static spring | Extension vs. mass; k = g/slope |
| Ohm's Law | A: cell internal resistance | V = E − Ir; r = −slope; intercept estimates E |
| Ohm's Law | B: ohmic resistor | V = IR; R = slope |
| Convex Lens | A: reciprocal distances | 1/v = −1/u + 1/f; f = 1/intercept |

All built-in models use SI units, except amplitude in degrees. Compound pendulum
uses k² = 0.080 m²; the spring uses k = 25 N/m; the cell uses E = 1.50 V and
r = 0.80 Ω; the resistor uses R = 10 Ω; the lens uses f = 0.150 m.
These device values are **declared simulation inputs**, not universal literature
constants. g = 9.81 m/s² is an approximate terrestrial reference.

Kater variant B illustrates the reversible-pendulum principle with a fixed moment
of inertia and conjugate pivot positions. It does not simulate adjusting movable
masses on a full Kater apparatus. The simple-pendulum mass check reports a slope,
not an unjustified gravity estimate. Percentage error against zero is undefined.

## Chemistry and custom equations

Unknown topics require `--equation`; the program does not invent a model from
search text. Supply a response expression in `x`, a physically valid range,
units, and (for a nonlinear response) transformations that make the fit linear.

Beer–Lambert calibration, with a model slope of 2.5 L/mmol at fixed path length:

```bash
python -m sci_lab "Beer-Lambert Calibration" --offline \
  --equation "2.5*x+0.02" --x-min 0.05 --x-max 0.8 \
  --accepted 2.5 --x-label "Concentration (mmol/L)" \
  --y-label "Absorbance (dimensionless)"
```

First-order decay, where a logarithmic transformation yields slope −0.3 s⁻¹:

```bash
python -m sci_lab "First-order Kinetics" --offline \
  --equation "exp(-0.3*x)" --x-min 0 --x-max 5 \
  --fit-y "log(y)" --accepted -0.3 \
  --x-label "Time (s)" --y-label "Relative concentration"
```

On Windows, put each example on one line, removing the trailing backslashes.

Allowed syntax: numeric constants, `x`, `pi`, `e`, `+ - * / **`, parentheses,
and one-argument `sqrt`, `sin`, `cos`, `exp`, `log`, `log10`, `abs`, `ellipk`.
Fit transforms may use both `x` and `y`. Trigonometric functions take radians.
`ellipk` uses parameter m, not the modulus. Powers are limited to ±16 and
expressions to 500 characters/100 AST nodes. No Python `eval`, imports, indexing,
attributes, strings or arbitrary function calls are permitted.

The generic model reports the **fitted slope** as its constant; `--accepted`
is the reference **slope in the transformed coordinates**. It does not perform
symbolic dimensional analysis, automatically derive a valid linearization, or
fit arbitrary nonlinear parameters. Verify these choices yourself. Undefined
domains (such as log of a nonpositive noisy response) produce a clear CLI error.

## Measurement model and uncertainty

The generator creates an ideal response at each true set point, then:

1. Adds Gaussian parallax/readout jitter to the recorded independent variable.
2. Adds independent Gaussian response jitter to each repeated reading.
3. Applies one Gaussian response offset shared by the entire simulated run.
4. Rounds readings to the configured instrument resolutions.
5. Computes sample mean, sample standard deviation and SE = SD / √n.

For pendulums, the default raw timing resolution is 0.01 s, independent timing
jitter SD is 0.18 s and shared timing-bias SD is 0.04 s. Length resolution is
0.001 m (0.1 cm), with parallax SD 0.0003 m. Amplitude uses 0.1 degree
resolution and 0.05 degree jitter. Raw trials and the actual realized bias are
retained. There is no target-error adjustment or rejection sampling.

```bash
python -m sci_lab "Simple Pendulum" --offline --seed 17 --trials 5 \
  --y-jitter 0.25 --bias-sd 0.06 --x-resolution 0.001
```

`--x-resolution`, `--x-jitter` use the independent-variable units;
`--y-resolution`, `--y-jitter`, `--bias-sd` use raw response units, which are
**20-cycle elapsed seconds** for pendulums. All jitter/bias values are standard
deviations. Resolutions must be positive; standard deviations may be zero.
You may use 2–100 trials and 4–1000 points, with at most 2000 raw readings per
report to keep documents manageable.

Analysis uses unweighted ordinary least squares with a freely fitted intercept:

- Covariance = residual variance × (XᵀX)⁻¹; residual degrees of freedom = n − 2.
- Parameter SE values are the square roots of the covariance diagonal.
- Derived constant uncertainty uses first-order gradient/covariance propagation.
- The slope's 95% confidence interval uses a Student-t distribution.
- Percentage error = 100 × |estimate − reference| / |reference|, when defined.
- Plot error bars propagate the response SE into transformed y at fixed x.

OLS treats measured x as exact. Its reported uncertainty excludes the full
effect of parallax, instrument calibration and common bias. Transforms can also
create correlated x/y errors and heteroscedasticity. Treat this as an introductory
analysis; a rigorous extension would include errors-in-variables fitting and
an explicit systematic uncertainty budget. In particular, h appears on both
axes in the compound-pendulum linearization. See residuals as well as R².

The tests check recovery of exact model constants and gravity accuracy over
100 seeds for each default pendulum. Typical error should remain below about
4%; a lower bound of 1% would be scientifically inappropriate because noisy
readings can happen to agree more closely with the reference.

## Research and offline fallback

Online mode independently attempts:

- Wikipedia REST summary and page HTML (math `alttext`) for background/equations.
- Crossref `/works` for three bibliographic discovery records.
- OpenAlex `/works` for three discovery records.
- A YouTube **search link** for educational lab demonstrations; no videos are
  downloaded or claimed to have been reviewed.

Built-in theory and a textbook background link are always present. Network
timeouts, HTTP errors (including authentication and rate limits), malformed
JSON and unexpected schemas fall back without removing the analytical model.
`research.json` records each provider's status. No remote content is executed.
Wikipedia content is attributed separately; consult the original page and its
CC BY-SA terms when reusing its text. Search metadata is marked **relevance
unverified**, and should be reviewed before use in an academic reference list.

`--timeout 4` sets a four-second connect/read timeout for each request. Requests
are sequential and are not retried automatically; several unavailable services
can therefore add delay. Use `--offline` for immediate network-free operation.
Requests read timeouts are inactivity limits, not a strict total run deadline.

OpenAlex supports basic keyless queries; optionally set `OPENALEX_API_KEY` in
your environment for your own account limits. The key is sent in an authorization
header and is never written into exported metadata. No key is necessary for
offline operation. Do not commit credentials.

API documentation:
[Wikimedia REST](https://www.mediawiki.org/wiki/Wikimedia_REST_API),
[MediaWiki REST](https://www.mediawiki.org/wiki/API:REST_API),
[Crossref REST](https://github.com/CrossRef/rest-api-doc),
[OpenAlex authentication](https://help.openalex.org/api/authentication/).

## MATLAB

1. Open the generated `analysis_<experiment>.m` in MATLAB.
2. Press **Run**. No Python installation, CSV loading or MATLAB toolboxes are needed.
3. Read slope, intercept, constant, one-sigma uncertainty and percentage error
   in the Command Window.
4. Inspect the three plots. A 300-dpi `matlab_analysis.png` is saved beside the script.

The script contains raw trials, measured independent values and full-precision
transformed arrays. It recomputes means and SE, fits with `polyfit`, calculates
regression covariance via QR decomposition, and propagates constant uncertainty.
The exported transformed arrays match Python; if you edit raw trials manually,
you must also update transformed arrays and their SE or regenerate the script.

The pytest suite verifies MATLAB structure and data export. MATLAB/Octave is not
required for tests; native MATLAB execution was not available during initial
validation. MATLAB's ordinary numeric results should agree with `analysis.json`
to floating-point precision. The Student-t interval is supplied by Python in
the report; it is not recomputed in MATLAB to avoid a Statistics Toolbox dependency.

## Repository map

| Path | Responsibility |
| --- | --- |
| `src/sci_lab/experiments_catalog.py` | Experiment definitions and variants |
| `src/sci_lab/equations.py` | Restricted arithmetic parser |
| `src/sci_lab/researcher.py` | Public research and offline fallback |
| `src/sci_lab/human_noise.py` | Instrument rounding, jitter, trials and SE |
| `src/sci_lab/analyzer.py` | OLS, covariance and derived constants |
| `src/sci_lab/matlab_exporter.py` | Standalone MATLAB source generation |
| `src/sci_lab/report_builder.py` | Figures, Markdown and Word documents |
| `src/sci_lab/__main__.py` | CLI and pipeline |
| `tests/test_sci_lab.py` | Scientific, parser, provider and export tests |
| `examples/` | Reproducible checked-in sample outputs |

## Development and publishing

```bash
python -m pip install -e ".[test]"
python -m pytest -q
python -m sci_lab --help
```

The GitHub Actions workflow runs offline tests on Python 3.10, 3.12 and 3.13.
Live endpoints are mocked in tests so outages do not break CI. Dependency minimums
are declared; versions are not pinned, so future dependency changes may require
maintenance. See [CONTRIBUTING.md](CONTRIBUTING.md) for adding a model.

This delivery includes an initialized Git repository on `main` and an initial
commit. To publish, create an **empty** GitHub repository named
`sci-lab-synthesizer` (without an automatically generated README), then run:

```bash
git remote add origin https://github.com/YOUR_USERNAME/sci-lab-synthesizer.git
git push -u origin main
```

The accompanying Git bundle is a portable alternative if an extraction tool
omits the `.git` directory: `git clone sci-lab-synthesizer.bundle sci-lab-synthesizer`.
No GitHub repository is created or pushed by the application.

## License

[MIT](LICENSE) for project code and original documentation. Retrieved third-party
content retains its original terms and attribution.
