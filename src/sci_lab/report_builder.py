"""Generate matching Markdown and Word reports and a headless Matplotlib figure."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from docx import Document
from docx.shared import Inches, Pt


NOTICE = "SIMULATED DATA — generated for learning and method development. No physical measurements were performed. Do not present these readings as collected laboratory evidence."


def plot_results(exp, data, result, path):
    fig, axes = plt.subplots(3, 1, figsize=(8, 10), constrained_layout=True)
    fig.suptitle(f"{exp.title}\nSIMULATED DATA | Variant {exp.variant}", fontsize=15, weight="bold")
    axes[0].errorbar(data.x_measured, data.Mean, yerr=data["Standard Error"], fmt="o", color="#126782", capsize=3, label="Simulated mean +/- SE")
    axes[0].plot(exp.x, exp.ideal(), color="#e88b32", label="Ideal model")
    axes[0].set(xlabel=exp.x_label, ylabel=exp.y_label)
    axes[0].legend(fontsize=9)
    axes[1].errorbar(data.fit_x, data.fit_y, yerr=data.fit_y_se, fmt="o", color="#126782", capsize=3)
    order = np.argsort(data.fit_x)
    axes[1].plot(data.fit_x.to_numpy()[order], (result.slope*data.fit_x + result.intercept).to_numpy()[order], color="#e88b32", label="OLS fit")
    axes[1].set(xlabel=exp.fit_x_label, ylabel=exp.fit_y_label)
    axes[1].legend()
    axes[2].scatter(data.fit_x, data.fit_y - result.slope*data.fit_x - result.intercept, color="#126782")
    axes[2].axhline(0, color="gray", linestyle="--")
    axes[2].set(xlabel=exp.fit_x_label, ylabel="Fit residual")
    for ax in axes:
        ax.grid(alpha=.2)
        ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(path, dpi=180)
    plt.close(fig)


def format_cell(value):
    return f"{value:.6g}" if isinstance(value, (float, np.floating)) else str(value)


def markdown_table(frame):
    def safe(value):
        return format_cell(value).replace("|", "\\|").replace("\n", " ")
    return "\n".join(["| " + " | ".join(map(str, frame.columns)) + " |",
                       "| " + " | ".join(["---"]*len(frame.columns)) + " |"] +
                      ["| " + " | ".join(safe(v) for v in row) + " |" for row in frame.itertuples(index=False, name=None)])


def build_reports(exp, data, result, research, metadata, out):
    out = Path(out)
    graph = out / "graph.png"
    plot_results(exp, data, result, graph)
    doc = Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(10)
    doc.sections[0].header.paragraphs[0].text = "SCI LAB SYNTHESIZER | SIMULATED DATA"
    doc.add_heading(exp.title, 0)
    doc.add_paragraph(NOTICE)
    md = [f"# {exp.title}", NOTICE]

    def section(title, text):
        doc.add_heading(title, 1)
        for paragraph in text.split("\n\n"):
            doc.add_paragraph(paragraph)
        md.extend([f"## {title}", text])

    def table(title, frame):
        doc.add_heading(title, 2)
        grid = doc.add_table(rows=1, cols=len(frame.columns))
        grid.style = "Light Shading Accent 1"
        for cell, value in zip(grid.rows[0].cells, frame.columns):
            cell.text = str(value)
        for row in frame.itertuples(index=False, name=None):
            for cell, value in zip(grid.add_row().cells, row):
                cell.text = format_cell(value)
        md.extend([f"### {title}", markdown_table(frame)])

    section("Aim", f"Investigate {exp.variants[exp.variant].lower()} using a reproducible simulation and estimate {exp.constant}.")
    section("Objectives", "1. Apply the analytical model and measurement resolution.\n\n2. Compare repeated readings and quantify repeatability.\n\n3. Fit the processed data and interpret uncertainty and model limitations.")
    section("Apparatus", "\n\n".join(exp.apparatus) + "\n\nThese describe the modelled experiment; no apparatus was used to collect the generated data.")
    section("Theoretical Background", exp.theory + f"\n\nImplemented response: y = {exp.equation}. Fit transformation: X = {exp.fit_x}; Y = {exp.fit_y}. Constant calculation: {exp.constant_formula}.")
    if research["summary"]:
        section("Retrieved Background", research["summary"] + "\n\nSource: Wikipedia summary; see references and article revision history. This supplementary text does not define the simulation.")
    if research["equations_from_source"]:
        section("Retrieved Equations (unvalidated source notation)", "\n\n".join(research["equations_from_source"]))
    section("Experiment Variants", "\n\n".join(f"{key}: {value}" + (" [SELECTED]" if key == exp.variant else "") for key, value in exp.variants.items()))
    section("Methodology", "Suggested physical procedure (not performed):\n\n" + "\n\n".join(f"{i}. {text}" for i, text in enumerate(exp.method, 1)) +
            f"\n\nSimulation: seed {metadata['seed']}; {metadata['trials']} trials; {exp.cycles} cycle(s) per reading. Ideal responses use x_target. The recorded independent variable includes Gaussian parallax jitter and instrument rounding. Each response receives independent Gaussian jitter, a shared run-level bias, and instrument rounding. No readings are selected or adjusted to reach a target result.")
    settings = metadata["noise"]
    section("Simulation Settings", "; ".join(f"{key} = {value:g}" for key, value in settings.items()) +
            f". Realized common response bias: {metadata['realized_response_bias']:.6g}. x settings use the units in '{exp.x_label}'; y settings use raw trial units: {metadata['raw_trial_quantity']}.")
    section("Raw & Processed Data Tables", f"All entries are simulated. Raw trials: {metadata['raw_trial_quantity']}. Mean and Standard Error: {exp.y_label}. SE = sample standard deviation / sqrt(trials), with timing values divided by {exp.cycles}. Full-precision data are in data.csv. x_target is a simulator truth value, not an observed reading.")
    trial_columns = list(data.filter(regex=r"^Trial ").columns)
    for start in range(0, len(trial_columns), 4):
        table(f"Raw readings {start+1}–{min(start+4, len(trial_columns))}", data[["x_target", "x_measured", *trial_columns[start:start+4]]])
    table("Response summary", data[["x_measured", "Mean", "Standard Error"]])
    table("Processed fit data", data[["fit_x", "fit_y", "fit_y_se"]])
    doc.add_heading("Embedded Graph", 1)
    doc.add_picture(str(graph), width=Inches(6))
    md.extend(["## Embedded Graph", "![Simulated readings, fitted line and residuals](graph.png)"])
    error = "Not defined (reference absent or zero)." if result.percent_error is None else f"{result.percent_error:.3f}%"
    reference = "No reference slope supplied." if exp.accepted is None else f"Reference: {exp.accepted:g} {exp.constant_unit}."
    section("Error Analysis", f"Slope = {result.slope:.7g} +/- {result.slope_se:.3g}; intercept = {result.intercept:.7g} +/- {result.intercept_se:.3g}.\n\n"
            f"{exp.constant} = {result.constant:.7g} +/- {result.constant_se:.3g} {exp.constant_unit} (1 sigma). {reference} Percentage error: {error}\n\n"
            f"Slope 95% Student-t interval: [{result.slope_ci95[0]:.7g}, {result.slope_ci95[1]:.7g}]. R-squared: {result.r_squared if result.r_squared is not None else 'undefined'}. Residual SD: {result.residual_sd:.4g}.\n\n" +
            "\n\n".join(result.warnings) + "\n\nInstrument rounding contributes quantization; parallax affects x; reaction time affects timing; a common bias does not shrink with repeated trials. A small percentage error alone does not validate an experiment.")
    extra = ""
    if exp.key == "compound_pendulum":
        extra = f" The intercept/slope estimate of k^2 is {result.intercept/result.slope:.5g} m^2."
    if exp.key == "simple_pendulum" and exp.variant == "C":
        extra = " Zero " + ("lies" if result.slope_ci95[0] <= 0 <= result.slope_ci95[1] else "does not lie") + " within the slope's 95% interval; interpret this finite noisy sample accordingly."
    section("Conclusion", f"The simulated data give {exp.constant} = {result.constant:.6g} +/- {result.constant_se:.3g} {exp.constant_unit}. Percentage error: {error}" + extra + " This result demonstrates the chosen model and analysis workflow; it is not empirical confirmation of the physical law.")
    section("Research Status and Demonstrations", "\n\n".join(f"{provider}: {status}" for provider, status in research["providers"].items()) +
            "\n\nEducational YouTube search (results not individually reviewed): " + research["youtube_search"] + "\n\nRetrieved/assembled: " + research["retrieved_at"])
    section("Formatted References", "\n\n".join(f"[{index}] {ref['authors']} ({ref['year']}). {ref['title']}. {ref['url']} [{ref['source']}]" for index, ref in enumerate(research["references"], 1)) +
            "\n\nBuilt-in reference values for springs, resistors and lenses are declared model inputs. g = 9.81 m/s^2 is an approximate terrestrial reference, not a location-specific measurement. Discovery records require relevance checks before scholarly citation.")
    md_path, doc_path = out / "report.md", out / "report.docx"
    md_path.write_text("\n\n".join(md) + "\n", encoding="utf-8")
    doc.save(doc_path)
    return md_path, doc_path, graph
