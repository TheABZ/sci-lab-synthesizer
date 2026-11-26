"""Analytical teaching models. All internal quantities use SI units."""

from dataclasses import dataclass, field
import re

import numpy as np

from .equations import evaluate

G = 9.81


@dataclass
class Experiment:
    key: str
    title: str
    variant: str
    variants: dict[str, str]
    x: np.ndarray
    equation: str
    x_label: str
    y_label: str
    fit_x: str = "x"
    fit_y: str = "y"
    fit_x_label: str = "x"
    fit_y_label: str = "y"
    constant: str = "slope"
    constant_unit: str = ""
    constant_formula: str = "slope"
    accepted: float | None = None
    x_resolution: float = 0.001
    y_resolution: float = 0.001
    x_jitter: float = 0.0003
    y_jitter: float = 0.001
    bias_sd: float = 0.0002
    cycles: int = 1
    apparatus: list[str] = field(default_factory=list)
    theory: str = ""
    method: list[str] = field(default_factory=list)
    reference_url: str = "https://openstax.org/subjects/science"

    def ideal(self, x=None):
        values = self.x if x is None else np.asarray(x, dtype=float)
        return np.broadcast_to(evaluate(self.equation, x=values), values.shape).copy()

    def transform(self, x, y):
        x, y = np.asarray(x), np.asarray(y)
        return (np.broadcast_to(evaluate(self.fit_x, x=x, y=y), x.shape).copy(),
                np.broadcast_to(evaluate(self.fit_y, x=x, y=y), y.shape).copy())


VARIANTS = {
    "simple_pendulum": {"A": "Small-angle period vs. length", "B": "Large-angle amplitude dependence",
                        "C": "Mass independence check"},
    "compound_pendulum": {"A": "Physical pendulum: period vs. pivot distance",
                          "B": "Kater principle: conjugate equal-period pivots"},
    "hookes_law": {"A": "Static extension vs. load mass"},
    "ohms_law": {"A": "Cell terminal voltage vs. current: internal resistance",
                 "B": "Resistor voltage vs. current: Ohm's law"},
    "convex_lens": {"A": "Reciprocal image distance vs. reciprocal object distance"},
}


def identify(query: str) -> str:
    text = re.sub(r"[^a-z0-9 ]", "", query.lower())
    for words, key in [(("compound", "kater", "physical pendulum", "reversible"), "compound_pendulum"),
                       (("pendulum",), "simple_pendulum"),
                       (("hooke", "spring constant"), "hookes_law"),
                       (("ohm", "internal resistance"), "ohms_law"),
                       (("convex lens", "focal length"), "convex_lens")]:
        if any(word in text for word in words):
            return key
    return "custom"


def detect_variants(query: str) -> dict[str, str]:
    return VARIANTS.get(identify(query), {"A": "User-specified custom analytical equation"}).copy()


def get_experiment(query: str, variant: str = "A", *, equation=None,
                   x_min=0.1, x_max=1.0, points=10, fit_x="x", fit_y="y",
                   accepted=None, x_label="x (user units)", y_label="y (user units)") -> Experiment:
    key = "custom" if equation is not None else identify(query)
    variants = VARIANTS.get(key, {"A": "User-specified custom analytical equation"})
    variant = variant.upper()
    if variant not in variants:
        raise ValueError(f"Choose variant from {', '.join(variants)}.")
    if not 4 <= points <= 1000:
        raise ValueError("Use 4 to 1000 data points.")
    exp = Experiment(key, query, variant, variants, np.linspace(.2, 1, points), "x", x_label, y_label)
    if key in ("simple_pendulum", "compound_pendulum"):
        exp.constant, exp.constant_unit, exp.accepted = "g", "m/s^2", G
        exp.constant_formula = "4*pi**2/slope"
        exp.cycles, exp.y_resolution = 20, .01
        exp.y_jitter, exp.bias_sd = .18, .04  # seconds for the total 20-cycle timing
        exp.y_label = "Period T (s)"
        exp.apparatus = ["Stopwatch (0.01 s)", "Metre rule (0.001 m)", "Support and pivot", "Pendulum"]
        exp.method = ["Set each listed length or pivot position and keep oscillations small unless testing amplitude.",
                      "Time 20 complete oscillations for each trial; divide by 20 to find the period.",
                      "Repeat independently, calculate the mean and standard error, and fit the transformed coordinates."]
        exp.reference_url = "https://openstax.org/books/university-physics-volume-1/pages/15-4-pendulums"
    if key == "simple_pendulum":
        exp.title = "Simple Pendulum"
        exp.x_label, exp.fit_x_label, exp.fit_y_label = "Length L (m)", "L (m)", "T^2 (s^2)"
        exp.equation, exp.fit_y = "2*pi*sqrt(x/9.81)", "y**2"
        exp.theory = "For a point bob and massless string at small angle, T = 2*pi*sqrt(L/g). Thus T^2 = (4*pi^2/g)L. Air drag and pivot friction are neglected."
        if variant == "B":
            exp.x = np.linspace(5, 70, points)
            exp.x_label = "Amplitude (degrees)"
            exp.equation = "4*sqrt(0.75/9.81)*ellipk(sin(x*pi/360)**2)"
            exp.fit_x, exp.fit_x_label = "ellipk(sin(x*pi/360)**2)**2", "K(sin(theta/2)^2)^2"
            exp.constant_formula = "16*0.75/slope"
            exp.x_resolution, exp.x_jitter = .1, .05
            exp.apparatus.append("Protractor (0.1 degree)")
            exp.method[0] = "Hold length at 0.75 m and vary initial amplitude using a protractor; assume negligible amplitude decay over the timing interval."
            exp.theory += " At fixed L = 0.75 m, T = 4*sqrt(L/g)*K(m), m = sin(theta/2)^2; scipy ellipk takes parameter m, not modulus. Fit T^2 against K(m)^2."
        elif variant == "C":
            exp.x = np.linspace(.05, .3, points)
            exp.x_label = exp.fit_x_label = "Bob mass (kg)"
            exp.equation = "2*pi*sqrt(0.75/9.81)"
            exp.constant, exp.constant_unit = "mass-dependence slope", "s^2/kg"
            exp.constant_formula, exp.accepted = "slope", 0.0
            exp.apparatus.append("Bob masses and balance (0.001 kg)")
            exp.method[0] = "Hold length at 0.75 m and initial angle small; vary bob mass while maintaining the same bob geometry."
            exp.theory += " Hold L = 0.75 m fixed and vary bob mass. A slope consistent with zero supports mass independence; percentage error against zero is undefined."
    elif key == "compound_pendulum":
        exp.title = "Compound Pendulum"
        exp.x = np.linspace(.08, .45, points)
        exp.x_label = "Pivot distance h from centre of mass (m)"
        exp.equation = "2*pi*sqrt((0.08+x**2)/(9.81*x))"
        exp.fit_x, exp.fit_y = "x**2", "x*y**2"
        exp.fit_x_label, exp.fit_y_label = "h^2 (m^2)", "h*T^2 (m s^2)"
        exp.theory = "The parallel-axis theorem gives T = 2*pi*sqrt((k^2+h^2)/(g*h)). Here k^2 = 0.080 m^2. Linearizing gives h*T^2 = (4*pi^2/g)h^2 + 4*pi^2*k^2/g. The intercept/slope ratio estimates k^2."
        if variant == "B":
            half = np.linspace(.16, .25, (points + 1)//2)
            exp.x = np.sort(np.concatenate([half, .08/half]))[:points]
            exp.title = "Kater's Reversible Pendulum Principle"
            exp.theory += " Conjugate distances h1*h2 = k^2 have equal ideal periods; opposite-side pivot separation is h1+h2. This models the reversible principle using a fixed inertia, not adjustable-mass tuning of a complete Kater apparatus. Both variants estimate g by the multi-position linearization."
    elif key == "hookes_law":
        exp.title = "Hooke's Law"
        exp.x = np.linspace(.05, .5, points)
        exp.equation = "x*9.81/25"
        exp.x_label = exp.fit_x_label = "Load mass (kg)"
        exp.y_label = exp.fit_y_label = "Extension (m)"
        exp.constant, exp.constant_unit, exp.constant_formula, exp.accepted = "k", "N/m", "9.81/slope", 25.0
        exp.theory = "Within the elastic limit, F = k*extension and F = m*g; extension = (g/k)m. The reference spring constant of 25 N/m is a simulation input, not a universal literature constant."
        exp.apparatus = ["Spring and support", "Mass set (0.001 kg)", "Metre rule (0.001 m)"]
        exp.reference_url = "https://openstax.org/books/university-physics-volume-1/pages/15-1-simple-harmonic-motion"
    elif key == "ohms_law":
        exp.title = "Ohm's Law and Internal Resistance"
        exp.x = np.linspace(.05, .5, points)
        exp.x_label = exp.fit_x_label = "Current (A)"
        exp.y_label = exp.fit_y_label = "Voltage (V)"
        exp.y_resolution, exp.y_jitter, exp.bias_sd = .01, .012, .005
        exp.constant, exp.constant_unit = "internal resistance r", "ohm"
        exp.equation, exp.constant_formula, exp.accepted = "1.5-0.8*x", "-slope", .8
        exp.theory = "For a cell, V = E - I*r. The negative slope gives internal resistance; the intercept gives E. Model inputs are E = 1.50 V and r = 0.80 ohm."
        if variant == "B":
            exp.equation, exp.constant_formula, exp.accepted = "10*x", "slope", 10.0
            exp.constant = "resistance R"
            exp.theory = "For an ohmic resistor at constant temperature, V = I*R. The slope gives R; the model reference is 10 ohm."
        exp.apparatus = ["Low-voltage supply", "Resistor or cell", "Ammeter (0.001 A)", "Voltmeter (0.01 V)"]
        exp.reference_url = "https://openstax.org/books/university-physics-volume-2/pages/10-1-electromotive-force"
    elif key == "convex_lens":
        exp.title = "Focal Length of a Convex Lens"
        exp.x = np.linspace(.23, .65, points)
        exp.equation = "1/(1/0.15-1/x)"
        exp.x_label, exp.y_label = "Object distance u (m)", "Image distance v (m)"
        exp.fit_x, exp.fit_y = "1/x", "1/y"
        exp.fit_x_label, exp.fit_y_label = "1/u (1/m)", "1/v (1/m)"
        exp.constant, exp.constant_unit, exp.constant_formula, exp.accepted = "f", "m", "1/intercept", .15
        exp.theory = "Using positive distances for a real object and real image, 1/f = 1/u + 1/v. Fit 1/v = -1/u + 1/f. The model lens has f = 0.150 m; keep u > f."
        exp.apparatus = ["Convex lens", "Optical bench (0.001 m)", "Illuminated object", "Screen"]
        exp.reference_url = "https://openstax.org/books/university-physics-volume-3/pages/2-4-thin-lenses"
    else:
        if not equation:
            raise ValueError("No built-in model matches. Supply --equation 'expression in x' and its range; researched text is never executed.")
        if not np.isfinite([x_min, x_max]).all() or x_min >= x_max:
            raise ValueError("Custom x range must be finite with x-min < x-max.")
        exp.x = np.linspace(x_min, x_max, points)
        exp.equation, exp.fit_x, exp.fit_y = equation, fit_x, fit_y
        exp.fit_x_label, exp.fit_y_label = f"{fit_x} (transformed units)", f"{fit_y} (transformed units)"
        exp.accepted = accepted
        if accepted is not None and not np.isfinite(accepted):
            raise ValueError("Accepted slope must be finite.")
        exp.theory = f"User-specified model: y = {equation}. Fit coordinates: X = {fit_x}, Y = {fit_y}. The reported constant is the fitted slope. The user must verify units, domain, linearization and physical validity."
        exp.apparatus = ["User-defined instruments; default resolutions are 0.001 in each declared unit"]
    if not exp.method:
        exp.method = ["Set the independent variable to each listed target value.",
                      "Record repeated response readings using the indicated instrument resolution.",
                      "Calculate mean, standard error and transformed fit coordinates; fit a straight line."]
    exp.ideal()  # validate equations before writing any files
    exp.transform(exp.x, exp.ideal())
    return exp
