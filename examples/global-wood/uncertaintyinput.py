import numpy as np
import pandas as pd


def _read_positive_sd(value, fieldname):
    """
    Read an optional standard deviation.

    Blank or nan means: retain the published default rule.
    A supplied value must be finite and greater than zero.
    """
    if pd.isna(value):
        return None

    value = float(value)

    if np.isfinite(value) == False or value <= 0:
        raise ValueError(fieldname + " must be finite and greater than zero.")

    return value


def applypriorsd(datastockspriors, dataflowspriors, covariancevec, m):
    """
    Apply optional row-specific prior standard deviations.

    This is an addition to the published Global Wood BaMFA workflow.
    The published prior.py is left unchanged.

    prior_sd is supported for:
      - child-process change-in-stock prior rows;
      - child-to-child prior flow rows.

    Blank/nan prior_sd values retain the covariance already constructed
    by prior.py.

    Parent-level prior_sd values are not propagated automatically because
    an aggregate standard deviation cannot be divided among child variables
    without additional assumptions about variances and correlations.

    Returns:
        covariancevecnew: covariance vector after optional overrides
        priorreport: rows for which prior_sd was applied
    """
    covariancevecnew = np.copy(covariancevec)
    priorreport = []

    if 'prior_sd' in datastockspriors.columns:
        for _, row in datastockspriors.iterrows():
            priorsd = _read_positive_sd(row['prior_sd'], 'prior_sd')

            if priorsd is None:
                continue

            if int(row['ParentProcess']) != 0:
                raise ValueError(
                    "prior_sd is supported only for child-level prior rows "
                    "in this demonstration. Parent-level prior uncertainty "
                    "is not propagated automatically."
                )

            priorindex = int(row['Processnumber'])
            defaultcovariance = covariancevecnew[priorindex]
            covariancevecnew[priorindex] = priorsd ** 2

            priorreport.append([
                'change-in-stock',
                row['Process'],
                priorindex,
                row['quantity'],
                priorsd,
                defaultcovariance,
                covariancevecnew[priorindex]
            ])

    if 'prior_sd' in dataflowspriors.columns:
        for _, row in dataflowspriors.iterrows():
            priorsd = _read_positive_sd(row['prior_sd'], 'prior_sd')

            if priorsd is None:
                continue

            if int(row['ParentProcessFlowfrom']) != 0 or int(row['ParentProcessFlowto']) != 0:
                raise ValueError(
                    "prior_sd is supported only for child-to-child prior flow "
                    "rows in this demonstration. Parent-level prior uncertainty "
                    "is not propagated automatically."
                )

            priorindex = m + int(row['Flownumberfrom']) * m + int(row['Flownumberto'])
            defaultcovariance = covariancevecnew[priorindex]
            covariancevecnew[priorindex] = priorsd ** 2

            priorreport.append([
                'flow',
                str(row['From']) + ' to ' + str(row['to']),
                priorindex,
                row['quantity'],
                priorsd,
                defaultcovariance,
                covariancevecnew[priorindex]
            ])

    priorreport = pd.DataFrame(
        priorreport,
        columns=[
            'type',
            'quantity',
            'model_index',
            'prior_mean_input',
            'prior_sd',
            'default_covariance',
            'applied_covariance'
        ]
    )

    return covariancevecnew, priorreport


def defineratiosd(dataratios):
    """
    Construct the ratio standard-deviation vector.

    The published Global Wood default is:
        max(0.1 * ratio, 0.01)

    A supplied ratio_sd overrides that default for that row.
    Blank/nan values retain the published default.

    Returns:
        sigmaratiovector: standard deviation used for each ratio row
        ratioreport: default and applied values for checking
    """
    ratiovector = dataratios['ratio'].to_numpy(dtype=float)
    defaultsigma = np.maximum(0.1 * ratiovector, 0.01)
    sigmaratiovector = np.copy(defaultsigma)
    supplied = np.full(ratiovector.shape[0], np.nan)

    if 'ratio_sd' in dataratios.columns:
        for i, value in enumerate(dataratios['ratio_sd']):
            ratiosd = _read_positive_sd(value, 'ratio_sd')

            if ratiosd is None:
                continue

            supplied[i] = ratiosd
            sigmaratiovector[i] = ratiosd

    ratioreport = pd.DataFrame({
        'ratio_row': np.arange(ratiovector.shape[0]),
        'ratio': ratiovector,
        'ratio_sd_input': supplied,
        'default_ratio_sd': defaultsigma,
        'applied_ratio_sd': sigmaratiovector
    })

    return sigmaratiovector, ratioreport
