# BaMFA: Individual Prior Variances

An extension of Bayesian material flow analysis (BaMFA) for specifying individual prior variances or standard deviations for material flows and changes in stocks.

[BaMFAHub](https://bamfahub.github.io/) · [Releases](https://github.com/BaMFAHub/BaMFA-Individual-Priors/releases)

## Input fields

Individual prior uncertainties can be specified by adding `priorvar` or `prior_sd` to the input tables for flow and stock change priors. The aluminium example uses TXT files, and the global wood example uses Excel worksheets.

| Field | Meaning |
| --- | --- |
| `quantity` | Input to the original prior mean calculation |
| `priorvar` | Variance parameter, in squared quantity units |
| `prior_sd` | Standard deviation parameter, in quantity units |

For non-negative flows, the variance and standard deviation refer to the normal distribution before truncation. The original rules for constructing prior means remain unchanged.

| Quantity | Uncertainty | Prior construction |
| --- | --- | --- |
| Supplied | Supplied | Original quantity rule; specified variance |
| Supplied | Missing | Original quantity and variance rules |
| Missing | Supplied | Mean calculated with the input row omitted; specified variance |
| Missing | Missing | Original prior calculated with the input row omitted |

Leave missing inputs blank or use `nan`. Uncertainty inputs must be finite and positive and refer to active child variables. If both fields are supplied, `priorvar` must equal `prior_sd**2` within a relative tolerance of `1e-9`. Duplicate child rows and invalid indices are rejected.

## Using the extension

Install the dependencies in a separate Python environment:

```bash
python -m pip install -r requirements.txt
```

After preprocessing, replace the call to `definepriors` with:

```python
from prior import definepriors
from prior_individual import definepriors_individual

priormean, covariancevec, truevalues, priorreport = definepriors_individual(
    definepriors, datastockspriors, dataflowspriors,
    availabledatafull, m, N,
    active_indices=availablechildstocksandflows,
    process_names=processnamesdict,
)
```

Use the final active indices after removing structural zeros. The optional `process_names` argument checks process labels against their indices. `priorreport` lists the specified uncertainties and resulting variance parameters. The original model must have sufficient input quantities to construct valid default priors.

## Examples

**Aluminium.** [Notebook](examples/aluminium/individual_priors.ipynb) · [Input files](examples/aluminium/data/)

Edit `aluminiumstocksprior_individual.txt` and `aluminiumflowsprior_individual.txt`. These copies of the original prior files contain an additional `priorvar` column, with example values of 4 for `Use_BC` and `SheetAndPlate to InternalRemelting`, respectively. All other entries in the new column are blank. The original TXT files are unchanged.

**Global wood.** [Notebook](examples/global-wood/individual_priors.ipynb) · [Input workbook](examples/global-wood/data/input-global-uncertainty-demo.xlsx)

Edit the `prior_sd` or `priorvar` columns in the `changesinstocks-prior-input` and `flows-prior-input` worksheets of the demonstration workbook from the BaMFA user guide.

From the repository root, construct the example priors:

```bash
python run_example.py aluminium
python run_example.py global-wood
```

Use `--mode baseline` for the original prior construction or `--mode compatibility` to use the extension without individual uncertainty inputs. Both modes use the original aluminium prior files or omit the optional uncertainty columns from the global wood inputs.

For a short sampling test, use the corresponding Conda environment:

```bash
conda env create -f examples/aluminium/environment.yml
conda run -n bamfa-aluminium python run_example.py aluminium --smoke

conda env create -f examples/global-wood/environment.yml
conda run -n bamfa python run_example.py global-wood --smoke
```

The sampling test uses one chain, 10 tuning iterations, and 10 posterior draws. Run the automated tests with `python -m pytest -q`.

## Related publications

Wang, J., Ray, K., Brito-Parada, P., Plancherel, Y., Bide, T., Mankelow, J., Morley, J., Stegemann, J. A., & Myers, R. (2024). Bayesian material flow analysis for systems with multiple levels of disaggregation and high dimensional data. *Journal of Industrial Ecology, 28*(6), 1409–1421. https://doi.org/10.1111/jiec.13550

Yayla, A., Mason, A. R., Wang, J., van Ewijk, S., & Myers, R. J. (2025). Global wood harvest is sufficient for climate-friendly transitions to timber cities. *Nature Sustainability, 8*(9), 1013–1025. https://doi.org/10.1038/s41893-025-01605-w

## Source and licence

Developed by Junyang Wang and Zongtai Shen.

- Aluminium: [BaMFA-Aluminium](https://github.com/BaMFAHub/BaMFA-Aluminium) (`6b66432`), based on [BayesianMFAcode](https://github.com/jwang727/BayesianMFAcode/commit/8be84747ed35812d0fe57dffbbdca4447e6e005b).
- Global wood: [globalwoodcycle](https://github.com/alperenyayla/globalwoodcycle/commit/0d7a31b448e4d1004c6fd304fc78834e0790efd0), adapted for PyMC 5 in the BaMFA user guide. [Published data](https://doi.org/10.5281/zenodo.10828213).

The original MIT licences are included in the example directories.
