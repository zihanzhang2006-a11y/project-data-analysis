![Project Data Analysis](docs/cover.svg)

# Project Data Analysis

[中文主页](README.md) · [Try the example](examples/README.md) · [Setup](docs/setup.md) · [Skill instructions](SKILL.md)

**A Codex skill for deciding what to test, running local statistics and checking the numbers behind a research report.** Designed around survey research, with Chinese-first instructions and an English quick start.

## Why did nine responses become eight observations?

A workshop has nine attendees. Did their scores change? The answer starts with a design question. Can each pre-test be linked to the same person's post-test?

With linked records, inspect the IDs and missing scores. With independent groups, choose an independent design. With anonymous and potentially overlapping samples, explain which comparisons the data support before fitting a model.

The [synthetic CSV](examples/paired.csv) contains one missing post-test. The eight complete pairs have means of 11.875 and 13.875. The mean change is **+2.00 points**, 95% CI [0.91, 3.09], paired t(7) = 4.3205, two-sided p ≈ 0.00348. There is no control group, so the change alone cannot establish a training effect.

## Start in Codex

Clone the repository into your skill directory. Use a new session that can discover the skill.

```bash
git clone https://github.com/zihanzhang2006-a11y/project-data-analysis.git ~/.agents/skills/project-data-analysis
cd ~/.agents/skills/project-data-analysis
```

> Use $project-data-analysis. I have a survey on service need, use and satisfaction. Which households reported a need but did not use the service? Start with the denominator and skip logic. Ask short multiple-choice questions only where the materials leave a consequential decision open. Give me a plan in English before running anything.

## Run a standalone example

From the repository root, use Python 3.11 or later. No credentials, model access or commercial statistics package is required for this example.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python examples/demo.py
```

The demo checks the sample count, mean change, test statistic, interval and p-value. Compare it with the [Stata](examples/paired.do) and [SPSS](examples/paired.sps) syntax. Native execution requires your own licensed installation. Optional bridges include [mcp-stata](https://github.com/tmonk/mcp-stata) and [IBM SPSS Assistant](https://github.com/chengamki-tech/ibm-spss-assistant).

### Verify the installation

Run `python -m unittest discover -s tests -v` with the Python dependencies installed. The [tests](tests) use synthetic inputs and require no commercial software. See the [native checks](examples/README.md) for a separate Stata or SPSS run.

Version 2.5.0 checks row widths, duplicate headers, report precision and conflicting test results. The Python runner uses exact two-sided permutation p-values for Spearman correlations with 3–8 complete pairs.

## What the skill does

- Clarifies the research question in everyday language, then maps measures, populations and missing-data rules to an analysis plan.
- Supports local Stata and SPSS through separately configured interfaces. The optional Python runner covers descriptive statistics, paired t tests, Pearson and Spearman correlations and ordinary least squares.
- Distinguishes process success from statistical evidence. It checks for missing tables, omitted predictors and truncated output, then asks the agent to inspect the estimates.
- Compares versions of a report at the precision originally published. Records changes in sample, coding, units and model specification.
- Verifies original results and reports sensitivity analyses alongside the baseline, including Holm adjustments where applicable. A result above the threshold never triggers a simulation.
- Creates a structured project directory with a decision log, variable definitions, reproducible syntax, output, reporting templates and an integrity manifest.

### Optional teaching mode

Only an explicit request starts a [synthetic lesson](references/automatic.md). The lesson uses fixed, fictional paired differences. It accepts no study data, model summaries or target p-values. Teaching files stay separate from research reports.

Read the [setup guide](docs/setup.md) before running native syntax. The workflow is agent-guided. Native integration was exercised on macOS with Stata MP 19 and SPSS Statistics 27. Validate other platforms locally. Keep identifiable data and raw logs out of public issues. Your agent may pass context to a model provider according to your configuration.

If you found the worked example useful, a **Star** helps other researchers find it. For bug reports, please share software versions and a minimal synthetic example in [Issues](https://github.com/zihanzhang2006-a11y/project-data-analysis/issues).

## License

[MIT](LICENSE). Third-party software and services retain their own licenses.
