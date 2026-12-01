"""Load the two example data sets with their original preprocessing functions."""
from pathlib import Path
import importlib.util
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_case(case, *, original_priors=False):
    directory = ROOT / case
    if case == 'aluminium':
        def read(name):
            return pd.read_csv(directory/'data'/f'aluminium{name}.txt', comment='#')
        stocks, flows, ratios = [read(k) for k in ('stock', 'flow', 'ratio')]
        suffix = '' if original_priors else '_individual'
        sp, fp = [read(k + suffix) for k in ('stocksprior', 'flowsprior')]
    elif case == 'global-wood':
        def read(name):
            return pd.read_excel(directory/'data/input-global-uncertainty-demo.xlsx', sheet_name=name)
        stocks, flows, sp, fp, ratios = [read(k) for k in ('changesinstocks-input','flows-input','changesinstocks-prior-input','flows-prior-input','ratios-input')]
    else:
        raise ValueError(case)
    pre = load_module(directory/'preprocessingagg.py', f'{case}_preprocessing')
    prior = load_module(directory/'prior.py', f'{case}_prior')
    available, ps, pf, names, flowmap, m, N = pre.preprocessing(stocks, flows)
    design, data, active, zeros, si, fi, ci = pre.createdesignmatrix(available, ps, pf, m, N)
    rv, rt, rb, active = pre.createratiomatrix(ratios, m, N, active)
    active = sorted(set(active) - set(zeros))
    return dict(case=case, directory=directory, baseline=prior.definepriors, sp=sp, fp=fp,
                ratios=ratios, available=available, m=m, N=N, active=active, names=names,
                model_args=(design, rt, rb, data, rv, active, m, si, fi, ci))


def construct(case, sp=None, fp=None):
    from prior_individual import definepriors_individual
    return definepriors_individual(case['baseline'], case['sp'] if sp is None else sp,
        case['fp'] if fp is None else fp, case['available'], case['m'], case['N'],
        active_indices=case['active'], process_names=case['names'])


def controlled_inputs(case):
    """Change two active prior variances without changing any quantity."""
    sp, fp = case['sp'].copy(), case['fp'].copy()
    for frame in (sp, fp):
        frame.drop(columns=['priorvar','prior_sd'], errors='ignore', inplace=True)
        frame['priorvar'] = np.nan
    m, active = case['m'], set(case['active'])
    for i, row in sp.iterrows():
        if row.get('ParentProcess', 0) == 0 and int(row['Processnumber']) in active:
            sp.loc[i, 'priorvar'] = 625.0 if case['case'] == 'global-wood' else 4.0
            break
    for i, row in fp.iterrows():
        if row.get('ParentProcessFlowfrom', 0) == 0 and row.get('ParentProcessFlowto', 0) == 0 and m + int(row['Flownumberfrom'])*m + int(row['Flownumberto']) in active:
            fp.loc[i, 'priorvar'] = 4.0
            break
    return sp, fp
