"""A reproducible measurement model, including repeatability and common bias."""

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

from .experiments_catalog import Experiment


@dataclass
class NoiseConfig:
    x_resolution: float
    y_resolution: float
    x_jitter: float
    y_jitter: float
    bias_sd: float

    def validate(self):
        values = np.array(list(asdict(self).values()))
        if not np.isfinite(values).all() or (values < 0).any():
            raise ValueError("Noise parameters must be finite and nonnegative.")
        if self.x_resolution <= 0 or self.y_resolution <= 0:
            raise ValueError("Instrument resolutions must be positive.")


def round_to_resolution(values, resolution):
    return np.round(np.asarray(values) / resolution) * resolution


def simulate(exp: Experiment, trials=3, seed=42, noise: NoiseConfig | None = None):
    """Return a notebook table and auditable simulation metadata.

    x_target is the true set point; x_measured includes parallax and rounding.
    Each trial records the response (20-cycle elapsed time for pendulums).
    A single run-level Gaussian response bias is shared by every reading.
    Mean and SE are in response units (period seconds for pendulums).
    """
    if not isinstance(trials, int) or not 2 <= trials <= 100:
        raise ValueError("Use 2 to 100 trials so sample standard error is defined.")
    noise = noise or NoiseConfig(*(getattr(exp, name) for name in NoiseConfig.__annotations__))
    noise.validate()
    rng = np.random.default_rng(seed)
    x_measured = round_to_resolution(exp.x + rng.normal(0, noise.x_jitter, exp.x.size), noise.x_resolution)
    bias = rng.normal(0, noise.bias_sd)
    ideal = exp.ideal()
    readings = round_to_resolution(
        ideal[:, None] * exp.cycles + bias + rng.normal(0, noise.y_jitter, (exp.x.size, trials)),
        noise.y_resolution)
    data = pd.DataFrame({"x_target": exp.x, "x_measured": x_measured})
    for index in range(trials):
        data[f"Trial {index + 1}"] = readings[:, index]
    data["Mean"] = readings.mean(axis=1) / exp.cycles
    data["Standard Error"] = readings.std(axis=1, ddof=1) / np.sqrt(trials) / exp.cycles
    data["fit_x"], data["fit_y"] = exp.transform(x_measured, data["Mean"].to_numpy())
    # First-order y propagation at fixed measured x; this is a repeatability bar,
    # not the full error budget (x uncertainty and shared bias are not included).
    y = data["Mean"].to_numpy()
    step = np.maximum(abs(y), 1) * 1e-6
    derivative = (exp.transform(x_measured, y + step)[1] - exp.transform(x_measured, y - step)[1])/(2*step)
    data["fit_y_se"] = abs(derivative) * data["Standard Error"]
    if not np.isfinite(data.to_numpy()).all():
        raise ValueError("Noise or transformation produced invalid data; adjust range/resolution.")
    metadata = {"simulated": True, "seed": seed, "trials": trials, "cycles": exp.cycles,
                "noise": asdict(noise), "realized_response_bias": float(bias),
                "raw_trial_quantity": "elapsed time for 20 cycles (s)" if exp.cycles == 20 else exp.y_label}
    return data, metadata
