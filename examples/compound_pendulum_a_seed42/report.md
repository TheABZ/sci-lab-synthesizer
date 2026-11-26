# Compound Pendulum

SIMULATED DATA — generated for learning and method development. No physical measurements were performed. Do not present these readings as collected laboratory evidence.

## Aim

Investigate physical pendulum: period vs. pivot distance using a reproducible simulation and estimate g.

## Objectives

1. Apply the analytical model and measurement resolution.

2. Compare repeated readings and quantify repeatability.

3. Fit the processed data and interpret uncertainty and model limitations.

## Apparatus

Stopwatch (0.01 s)

Metre rule (0.001 m)

Support and pivot

Pendulum

These describe the modelled experiment; no apparatus was used to collect the generated data.

## Theoretical Background

The parallel-axis theorem gives T = 2*pi*sqrt((k^2+h^2)/(g*h)). Here k^2 = 0.080 m^2. Linearizing gives h*T^2 = (4*pi^2/g)h^2 + 4*pi^2*k^2/g. The intercept/slope ratio estimates k^2.

Implemented response: y = 2*pi*sqrt((0.08+x**2)/(9.81*x)). Fit transformation: X = x**2; Y = x*y**2. Constant calculation: 4*pi**2/slope.

## Experiment Variants

A: Physical pendulum: period vs. pivot distance [SELECTED]

B: Kater principle: conjugate equal-period pivots

## Methodology

Suggested physical procedure (not performed):

1. Set each listed length or pivot position and keep oscillations small unless testing amplitude.

2. Time 20 complete oscillations for each trial; divide by 20 to find the period.

3. Repeat independently, calculate the mean and standard error, and fit the transformed coordinates.

Simulation: seed 42; 3 trials; 20 cycle(s) per reading. Ideal responses use x_target. The recorded independent variable includes Gaussian parallax jitter and instrument rounding. Each response receives independent Gaussian jitter, a shared run-level bias, and instrument rounding. No readings are selected or adjusted to reach a target result.

## Simulation Settings

x_resolution = 0.001; y_resolution = 0.01; x_jitter = 0.0003; y_jitter = 0.18; bias_sd = 0.04. Realized common response bias: 0.0351759. x settings use the units in 'Pivot distance h from centre of mass (m)'; y settings use raw trial units: elapsed time for 20 cycles (s).

## Raw & Processed Data Tables

All entries are simulated. Raw trials: elapsed time for 20 cycles (s). Mean and Standard Error: Period T (s). SE = sample standard deviation / sqrt(trials), with timing values divided by 20. Full-precision data are in data.csv. x_target is a simulator truth value, not an observed reading.

### Raw readings 1–3

| x_target | x_measured | Trial 1 | Trial 2 | Trial 3 |
| --- | --- | --- | --- | --- |
| 0.08 | 0.08 | 41.87 | 41.74 | 41.93 |
| 0.121111 | 0.121 | 35.59 | 35.35 | 35.57 |
| 0.162222 | 0.162 | 32.34 | 32.67 | 32.51 |
| 0.203333 | 0.204 | 31 | 30.91 | 31.25 |
| 0.244444 | 0.244 | 30.34 | 30.29 | 30.31 |
| 0.285556 | 0.285 | 30.31 | 30.28 | 30.29 |
| 0.326667 | 0.327 | 30.45 | 30.75 | 30.29 |
| 0.367778 | 0.368 | 30.64 | 30.58 | 30.84 |
| 0.408889 | 0.409 | 31.43 | 31.21 | 31.08 |
| 0.45 | 0.45 | 31.68 | 31.94 | 31.96 |

### Response summary

| x_measured | Mean | Standard Error |
| --- | --- | --- |
| 0.08 | 2.09233 | 0.00280377 |
| 0.121 | 1.77517 | 0.00384419 |
| 0.162 | 1.62533 | 0.00476387 |
| 0.204 | 1.55267 | 0.00508538 |
| 0.244 | 1.51567 | 0.000726483 |
| 0.285 | 1.51467 | 0.000440959 |
| 0.327 | 1.52483 | 0.00674125 |
| 0.368 | 1.53433 | 0.00392994 |
| 0.409 | 1.562 | 0.00510718 |
| 0.45 | 1.593 | 0.00450925 |

### Processed fit data

| fit_x | fit_y | fit_y_se |
| --- | --- | --- |
| 0.0064 | 0.350229 | 0.000938627 |
| 0.014641 | 0.381297 | 0.00165143 |
| 0.026244 | 0.427957 | 0.00250869 |
| 0.041616 | 0.491798 | 0.00322153 |
| 0.059536 | 0.560528 | 0.00053734 |
| 0.081225 | 0.653851 | 0.000380706 |
| 0.106929 | 0.760313 | 0.00672265 |
| 0.135424 | 0.866338 | 0.00443796 |
| 0.167281 | 0.997896 | 0.00652553 |
| 0.2025 | 1.14194 | 0.00646491 |

## Embedded Graph

![Simulated readings, fitted line and residuals](graph.png)

## Error Analysis

Slope = 4.040066 +/- 0.0141; intercept = 0.3231238 +/- 0.00149.

g = 9.771727 +/- 0.034 m/s^2 (1 sigma). Reference: 9.81 m/s^2. Percentage error: 0.390%

Slope 95% Student-t interval: [4.007634, 4.072497]. R-squared: 0.9999030660957801. Residual SD: 0.002838.

Uncertainties are 1-sigma OLS regression uncertainties. Shared calibration bias and x measurement uncertainty are not included; this is not a complete uncertainty budget.

Transformed data may be heteroscedastic; unweighted OLS is an introductory approximation.

Instrument rounding contributes quantization; parallax affects x; reaction time affects timing; a common bias does not shrink with repeated trials. A small percentage error alone does not validate an experiment.

## Conclusion

The simulated data give g = 9.77173 +/- 0.034 m/s^2. Percentage error: 0.390% The intercept/slope estimate of k^2 is 0.07998 m^2. This result demonstrates the chosen model and analysis workflow; it is not empirical confirmation of the physical law.

## Research Status and Demonstrations

wikipedia: offline: built-in fallback

crossref: offline: built-in fallback

openalex: offline: built-in fallback

Educational YouTube search (results not individually reviewed): https://www.youtube.com/results?search_query=Compound+Pendulum+undergraduate+laboratory+demonstration

Retrieved/assembled: 2026-11-26T13:56:28.449125+00:00

## Formatted References

[1] OpenStax (n.d.). OpenStax science textbook: background reading. https://openstax.org/books/university-physics-volume-1/pages/15-4-pendulums [built-in reading]

Built-in reference values for springs, resistors and lenses are declared model inputs. g = 9.81 m/s^2 is an approximate terrestrial reference, not a location-specific measurement. Discovery records require relevance checks before scholarly citation.
