# BaMFA: Individual Prior Variances

An extension of Bayesian material flow analysis (BaMFA) for specifying individual prior variances for material flows and changes in stocks. The extension preserves the original model's prior construction rules and applies explicitly supplied uncertainty values to selected latent variables.

[BaMFAHub](https://bamfahub.github.io/) · [Releases](https://github.com/BaMFAHub/BaMFA-Individual-Priors/releases)

The extension combines the individual variance input developed by Junyang Wang with the optional standard deviation input developed by Zongtai Shen for the BaMFA User Guide.

## Input fields

Add either or both of the following optional columns to the existing flow and change-in-stock prior input files. Aluminium uses comma-separated TXT files and Global Wood uses Excel worksheets.

| Field | Meaning |
| --- | --- |
| `quantity` | Input to the original model's prior mean construction |
| `priorvar` | Variance parameter of the underlying normal distribution, in squared quantity units |
| `prior_sd` | Standard deviation parameter of the underlying normal distribution, in quantity units |

For non-negative flows, the model uses a truncated normal distribution. `priorvar` specifies the variance of the normal distribution before truncation, rather than the realised variance of the truncated distribution. Similarly, `quantity` is not necessarily the expectation of the final prior distribution: the Aluminium baseline rounds supplied quantities to a power of ten and the Global Wood baseline uses their original values.

| Quantity input | Uncertainty input | Prior construction |
| --- | --- | --- |
| Supplied | Supplied | Original quantity rule; specified variance |
| Supplied | Missing | Original quantity and variance rules |
| Missing | Supplied | Prior mean from the baseline with that input row omitted; specified variance |
| Missing | Missing | Baseline with that input row omitted |

Missing means a blank or `nan`. If an entire quantity column is absent, it is treated as missing. The baseline still requires sufficient valid inputs to construct finite prior parameters. In particular, the original Global Wood default depends on the mean of valid child flow prior quantities. If it cannot construct valid parameters, the extension raises an error rather than substituting a new default.

If both uncertainty fields are supplied, `priorvar` must equal `prior_sd**2` within relative numerical tolerance of 1e-9. Supplied uncertainty must imply a finite, strictly positive variance. Duplicate child prior rows, invalid indices, mismatched process labels (when a process registry is supplied), and uncertainty for parent or inactive variables are rejected. Aggregate uncertainty is not propagated to child variables.

## Using the extension

Install the dependencies for the prior construction and regression tests in a separate Python environment:

```bash
python -m pip install -r requirements.txt
python -m pytest -q
```

After the original preprocessing and construction of the final active variable indices, replace the original call to `definepriors` with:

```python
from prior import definepriors
from prior_individual import definepriors_individual

priormean, covariancevec, truevalues, priorreport = definepriors_individual(
    definepriors,
    datastockspriors,
    dataflowspriors,
    availabledatafull,
    m,
    N,
    active_indices=availablechildstocksandflows,
    process_names=processnamesdict,
)
```

Use the final active indices after structural zeros have been removed. The optional `process_names` argument checks process labels against the numeric indices. The returned arrays have the same layout as the original BaMFA prior vectors. The report lists the variable, index, input quantity, underlying normal location, supplied uncertainty, original variance, and applied variance. 

## Examples

- [Aluminium](examples/aluminium/individual_priors.ipynb): original TXT input files.
- [Global Wood](examples/global-wood/individual_priors.ipynb): optional uncertainty demonstration workbook.

From the repository root, run the prior checks with:

```bash
python -m pip install -r requirements.txt
python -m pytest -q
python run_example.py aluminium
python run_example.py global-wood
```

For sampling, use the environment corresponding to each example:

```bash
conda env create -f examples/aluminium/environment.yml
conda run -n bamfa-aluminium python run_example.py aluminium --smoke

conda env create -f examples/global-wood/environment.yml
conda run -n bamfa python run_example.py global-wood --smoke
```

The optional sampling test uses one chain, 10 tuning iterations, and 10 posterior draws. The original model files retain their sampling settings.

## Related publications

Wang, J., Ray, K., Brito-Parada, P., Plancherel, Y., Bide, T., Mankelow, J., Morley, J., Stegemann, J. A., & Myers, R. (2024). Bayesian material flow analysis for systems with multiple levels of disaggregation and high dimensional data. *Journal of Industrial Ecology, 28*(6), 1409–1421. https://doi.org/10.1111/jiec.13550

Yayla, A., Mason, A. R., Wang, J., van Ewijk, S., & Myers, R. J. (2025). Global wood harvest is sufficient for climate-friendly transitions to timber cities. *Nature Sustainability, 8*(9), 1013–1025. https://doi.org/10.1038/s41893-025-01605-w

## Source and licence

- Aluminium: [BaMFA-Aluminium](https://github.com/BaMFAHub/BaMFA-Aluminium), snapshot `6b66432b8bb2309322045bcf75ae21a7d48184f5`, derived from [BayesianMFAcode](https://github.com/jwang727/BayesianMFAcode), source commit `8be84747ed35812d0fe57dffbbdca4447e6e005b`.
- Global Wood: [globalwoodcycle](https://github.com/alperenyayla/globalwoodcycle), source commit `0d7a31b448e4d1004c6fd304fc78834e0790efd0`; the example uses the supplied later-PyMC User Guide adaptation and uncertainty demonstration workbook. [Published input and output data](https://doi.org/10.5281/zenodo.10828213) and [interactive Sankey diagrams](https://alperenyayla.github.io/globalwoodcycle/).

The original MIT notices are included in the example directories.
