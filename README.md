# BaMFA: Individual Prior Variances

An extension of Bayesian material flow analysis (BaMFA) for specifying individual prior variances or standard deviations for material flows and changes in stocks.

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

Leave missing inputs blank or use `nan`. If both uncertainty fields are supplied, `priorvar` must equal `prior_sd**2` within a relative tolerance of 1e-9. Uncertainty inputs must be finite, positive, and refer to active child variables. Duplicate child rows and invalid indices are rejected. The original model must have sufficient quantities to construct valid default priors.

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

Use the final active indices after structural zeros have been removed. The optional `process_names` argument checks process labels against the numeric indices. The returned vectors follow the original model layout; `priorreport` lists the supplied and applied uncertainty values.

## Examples

### Aluminium

[Notebook](examples/aluminium/individual_priors.ipynb) · [Input files](examples/aluminium/data/)

The original `aluminiumstocksprior.txt` and `aluminiumflowsprior.txt` are unchanged. The default example reads `aluminiumstocksprior_individual.txt` and `aluminiumflowsprior_individual.txt` instead. These copies contain one additional column, `priorvar`, with the following example inputs:

| File | Variable | `priorvar` |
| --- | --- | ---: |
| `aluminiumstocksprior_individual.txt` | Use_BC | 4 |
| `aluminiumflowsprior_individual.txt` | SheetAndPlate to InternalRemelting | 4 |

All other entries in the new column are blank. All original quantities, indices, and observations are unchanged. Edit the `_individual.txt` files to specify uncertainty; the original TXT files are used with `--mode baseline` or `--mode compatibility`. Files without optional uncertainty columns use the original prior rules.

### Global Wood

[Notebook](examples/global-wood/individual_priors.ipynb) · [Input workbook](examples/global-wood/data/input-global-uncertainty-demo.xlsx)

The User Guide demonstration workbook supplies `prior_sd` in the stock change and flow prior worksheets. Edit these worksheets to specify uncertainty. The baseline and compatibility modes omit the optional uncertainty columns.

From the repository root, construct the example priors without sampling:

```bash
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

The sampling test uses one chain, 10 tuning iterations, and 10 posterior draws. The original model files retain their sampling settings.

## Related publications

Wang, J., Ray, K., Brito-Parada, P., Plancherel, Y., Bide, T., Mankelow, J., Morley, J., Stegemann, J. A., & Myers, R. (2024). Bayesian material flow analysis for systems with multiple levels of disaggregation and high dimensional data. *Journal of Industrial Ecology, 28*(6), 1409–1421. https://doi.org/10.1111/jiec.13550

Yayla, A., Mason, A. R., Wang, J., van Ewijk, S., & Myers, R. J. (2025). Global wood harvest is sufficient for climate-friendly transitions to timber cities. *Nature Sustainability, 8*(9), 1013–1025. https://doi.org/10.1038/s41893-025-01605-w

## Source and licence

- Aluminium: [BaMFA-Aluminium](https://github.com/BaMFAHub/BaMFA-Aluminium), snapshot `6b66432b8bb2309322045bcf75ae21a7d48184f5`, derived from [BayesianMFAcode](https://github.com/jwang727/BayesianMFAcode), source commit `8be84747ed35812d0fe57dffbbdca4447e6e005b`.
- Global Wood: [globalwoodcycle](https://github.com/alperenyayla/globalwoodcycle), source commit `0d7a31b448e4d1004c6fd304fc78834e0790efd0`; the example uses the supplied later-PyMC User Guide adaptation and uncertainty demonstration workbook. [Published input and output data](https://doi.org/10.5281/zenodo.10828213) and [interactive Sankey diagrams](https://alperenyayla.github.io/globalwoodcycle/).

The original MIT notices are included in the example directories.
