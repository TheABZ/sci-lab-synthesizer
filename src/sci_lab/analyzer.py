"""Ordinary least squares and first-order covariance propagation."""

from dataclasses import asdict, dataclass

import numpy as np
from scipy.stats import t

from .equations import evaluate


@dataclass
class Analysis:
    slope: float
    intercept: float
    slope_se: float
    intercept_se: float
    covariance: list
    residual_sd: float
    r_squared: float | None
    constant: float
    constant_se: float
    percent_error: float | None
    slope_ci95: list
    warnings: list[str]

    def to_dict(self):
        return asdict(self)


def analyze(exp, data):
    x, y = data["fit_x"].to_numpy(), data["fit_y"].to_numpy()
    if len(x) < 4 or not np.isfinite([x, y]).all() or np.ptp(x) <= 1e-14:
        raise ValueError("Regression needs at least four finite points with distinct x values.")
    coefficients, covariance = np.polyfit(x, y, 1, cov=True)
    slope, intercept = coefficients
    residuals = y - np.polyval(coefficients, x)
    sse = float(residuals @ residuals)
    sst = float(np.sum((y - y.mean())**2))
    constant = float(evaluate(exp.constant_formula, slope=slope, intercept=intercept))
    gradient = []
    for index in range(2):
        step = max(abs(coefficients[index]), 1) * 1e-6
        plus, minus = coefficients.copy(), coefficients.copy()
        plus[index] += step
        minus[index] -= step
        gradient.append(float((evaluate(exp.constant_formula, slope=plus[0], intercept=plus[1])
                              - evaluate(exp.constant_formula, slope=minus[0], intercept=minus[1]))/(2*step)))
    constant_se = float(np.sqrt(max(0, np.array(gradient) @ covariance @ gradient)))
    se = np.sqrt(np.maximum(np.diag(covariance), 0))
    margin = t.ppf(.975, len(x)-2) * se[0]
    warnings = ["Uncertainties are 1-sigma OLS regression uncertainties. Shared calibration bias and x measurement uncertainty are not included; this is not a complete uncertainty budget.",
                "Transformed data may be heteroscedastic; unweighted OLS is an introductory approximation."]
    r_squared = 1 - sse/sst if sst > 1e-24 else None
    if r_squared is not None and r_squared < .95:
        warnings.append("Low R-squared: inspect residuals, the selected model and linearization. A null-slope experiment need not have a high R-squared.")
    return Analysis(float(slope), float(intercept), float(se[0]), float(se[1]), covariance.tolist(),
                    float(np.sqrt(sse/(len(x)-2))), r_squared, constant, constant_se,
                    abs(constant-exp.accepted)/abs(exp.accepted)*100 if exp.accepted not in (None, 0) else None,
                    [float(slope-margin), float(slope+margin)], warnings)
