"""Optional diagonal prior variance inputs for the BaMFA stock/flow index layout."""
import numpy as np
import pandas as pd

REPORT_COLUMNS = ['type', 'quantity', 'model_index', 'prior_mean_input',
                  'prior_mean', 'prior_sd', 'priorvar', 'default_covariance',
                  'applied_covariance', 'input_field']


def _number(value, field):
    if pd.isna(value) or (isinstance(value, str) and value.strip().lower() in ('', 'nan')):
        return None
    try:
        result = float(value)
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError(f'{field} must be numeric or missing.') from exc
    if not np.isfinite(result):
        raise ValueError(f'{field} must be finite.')
    return result


def _variance(row):
    sd = _number(row.get('prior_sd', np.nan), 'prior_sd')
    var = _number(row.get('priorvar', np.nan), 'priorvar')
    if sd is not None:
        squared = sd * sd
        if sd <= 0 or not np.isfinite(squared) or squared <= 0:
            raise ValueError('prior_sd must imply a finite positive variance.')
        if var is not None and not np.isclose(var, squared, rtol=1e-9, atol=0):
            raise ValueError('priorvar and prior_sd disagree.')
    if var is not None and var <= 0:
        raise ValueError('priorvar must be positive.')
    field = 'priorvar + prior_sd' if var is not None and sd is not None else (
        'priorvar' if var is not None else 'prior_sd')
    return (var if var is not None else sd * sd if sd is not None else None), field


def _index(value, limit, field):
    number = _number(value, field)
    if number is None or not number.is_integer() or not 0 <= number < limit:
        raise ValueError(f'{field} must be an integer in [0, {limit}).')
    return int(number)


def definepriors_individual(baseline, datastockspriors, dataflowspriors,
                            availabledatafull, m, N, *, active_indices, process_names=None):
    """Return baseline mean, overridden variance, reference values and an override report.

    `baseline` is the model's original definepriors function. Missing quantity
    rows are omitted from its inputs; their uncertainty can still be applied.
    The full vector uses stock indices 0..m-1 and flow index m + i*m + j.
    `active_indices` must be the final indices selected by the model, after
    structural zeros and parent quantities have been resolved.
    """
    if not isinstance(m, (int, np.integer)) or m <= 0 or N != m + m*m:
        raise ValueError('Expected N = m + m*m with positive integer m.')
    active = {_index(i, N, 'active index') for i in active_indices}
    prepared, overrides, seen = [], [], set()
    for frame, isflow in ((datastockspriors, False), (dataflowspriors, True)):
        if not frame.columns.is_unique:
            raise ValueError('Duplicate input columns.')
        frame = frame.copy(deep=True)
        keys = ['Flownumberfrom', 'Flownumberto'] if isflow else ['Processnumber']
        flags = ['ParentProcessFlowfrom', 'ParentProcessFlowto'] if isflow else ['ParentProcess']
        if any(k not in frame for k in keys):
            raise ValueError(f'Missing index columns: {keys}')
        if 'quantity' not in frame:
            frame['quantity'] = np.nan
        keep, quantities = [], []
        for _, row in frame.iterrows():
            q = _number(row['quantity'], 'quantity')
            var, field = _variance(row)
            parent = any(_index(row[f], 2, f) == 1 for f in flags if f in frame)
            keep.append(q is not None)
            quantities.append(np.nan if q is None else q)
            if parent:
                if var is not None:
                    raise ValueError('Parent prior uncertainty cannot be assigned to child variables.')
                continue
            ids = [_index(row[k], m, k) for k in keys]
            if process_names is not None:
                labels = ('From', 'to') if isflow else ('Process',)
                for node, label in zip(ids, labels):
                    expected = process_names.get(str(node), process_names.get(node))
                    if expected is None:
                        raise ValueError(f'Missing process name for index {node}.')
                    if label in row and str(row[label]).strip().casefold() != str(expected).strip().casefold():
                        raise ValueError(f'{label} does not match process index {node}.')
            index = m + ids[0]*m + ids[1] if isflow else ids[0]
            if index in seen:
                raise ValueError(f'Duplicate prior row at model index {index}.')
            seen.add(index)
            if isflow and q is not None and q < 0:
                raise ValueError('Flow prior quantity must be non-negative.')
            if var is None:
                continue
            if index not in active:
                raise ValueError(f'Prior variance targets inactive model index {index}.')
            name = f"{row.get('From', ids[0])} to {row.get('to', ids[-1])}" if isflow else str(row.get('Process', ids[0]))
            overrides.append(('flow' if isflow else 'change-in-stock', name, index, q, var, field))
        frame['quantity'] = np.asarray(quantities, dtype=float)
        prepared.append(frame.loc[np.asarray(keep, dtype=bool)].drop(columns=['priorvar', 'prior_sd'], errors='ignore').copy())
    with np.errstate(over='raise', invalid='ignore'):
        mu, cov, true = baseline(*prepared, np.array(availabledatafull, copy=True), m, N)
    mu, cov, true = (np.array(v, dtype=float, copy=True) for v in (mu, cov, true))
    if any(v.shape != (N,) for v in (mu, cov, true)):
        raise ValueError('Baseline returned unexpected vector shapes.')
    if not np.isfinite(mu).all() or not np.isfinite(cov).all() or np.any(cov <= 0):
        raise ValueError('Baseline prior is invalid; check quantities and default prior construction.')
    report = []
    for kind, name, index, q, var, field in overrides:
        report.append((kind, name, index, q, mu[index], np.sqrt(var), var, cov[index], var, field))
        cov[index] = var
    return mu, cov, true, pd.DataFrame(report, columns=REPORT_COLUMNS)
