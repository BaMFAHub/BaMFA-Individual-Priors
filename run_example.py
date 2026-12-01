"""Construct example priors and optionally run a short sampling test."""
import argparse
from pathlib import Path
import sys

import numpy as np
import pandas as pd

from examples.workflow import load_case, construct, load_module


def prepare(case_name, mode, jw_input_dir=None):
    case = load_case(case_name, original_priors=mode in ('baseline', 'compatibility'))
    s, f = (case[k].drop(columns=['prior_sd','priorvar'], errors='ignore') for k in ('sp','fp'))
    if mode == 'baseline':
        mu, v, true = case['baseline'](s.copy(), f.copy(), case['available'].copy(), case['m'], case['N'])
        report = pd.DataFrame()
    elif mode == 'compatibility':
        mu,v,true,report = construct(case,s,f)
    elif mode == 'individual':
        mu,v,true,report = construct(case)
    elif mode == 'jw' and case_name == 'aluminium' and jw_input_dir is not None:
        p = Path(jw_input_dir)
        s = pd.read_csv(p/'aluminiumstocksprior_test.txt', comment='#')
        f = pd.read_csv(p/'aluminiumflowsprior_test.txt', comment='#')
        mu,v,true,report = construct(case,s,f)
    else:
        raise ValueError('JW mode requires Aluminium and --jw-input-dir.')
    return case, (mu,v,true), report


def smoke_test(case, vectors):
    directory = case['directory']
    sys.path.insert(0, str(directory))
    filename = ('model.py' if case['case'] == 'aluminium'
                else 'model_pymc_uncertainty_demo.py')
    module = load_module(directory / filename, 'smoke_sampler')
    original_sample = module.sample

    def short_sample(draws, **kwargs):
        kwargs.update(draws=10, tune=10, chains=1, cores=1,
                      compute_convergence_checks=False, progressbar=False)
        return original_sample(**kwargs)

    module.sample = short_sample
    try:
        trace, _ = module.mfamodel(*vectors[:2], *case['model_args'], 1, 1)
    finally:
        module.sample = original_sample
        sys.path.remove(str(directory))
    if trace.posterior.sizes['chain'] != 1 or trace.posterior.sizes['draw'] != 10:
        raise RuntimeError('Unexpected sampling dimensions.')
    for name in ('stocks', 'flows'):
        if not np.isfinite(trace.posterior[name].values).all():
            raise RuntimeError(f'Non-finite posterior values: {name}')
    print('Smoke test passed.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', choices=['aluminium', 'global-wood'])
    parser.add_argument('--mode', choices=['baseline', 'compatibility', 'individual', 'jw'],
                        default='individual')
    parser.add_argument('--jw-input-dir')
    parser.add_argument('--smoke', action='store_true')
    args = parser.parse_args()
    case, vectors, report = prepare(args.case, args.mode, args.jw_input_dir)
    print(f"{args.case}: {len(report)} individual prior inputs")
    if not report.empty:
        print(report.to_string(index=False))
    if args.smoke:
        smoke_test(case, vectors)


if __name__ == '__main__':
    main()
