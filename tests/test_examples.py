import numpy as np
import pandas as pd
import pytest
from examples.workflow import load_case, construct, controlled_inputs, load_module


@pytest.fixture(scope='module',params=['aluminium','global-wood'])
def case(request):
    return load_case(request.param)


def plain(case):
    return tuple(case[k].drop(columns=['priorvar','prior_sd'],errors='ignore') for k in ('sp','fp'))


def test_exact_baseline(case):
    s,f=plain(case)
    expected=case['baseline'](s.copy(),f.copy(),case['available'].copy(),case['m'],case['N'])
    for result in [construct(case,s,f),construct(case,s.assign(priorvar=np.nan),f.assign(prior_sd=np.nan))]:
        for actual,original in zip(result[:3],expected): np.testing.assert_array_equal(actual,original)
        assert result[3].empty


def test_controlled(case):
    s,f=plain(case); base=construct(case,s,f); s,f=controlled_inputs(case); new=construct(case,s,f)
    np.testing.assert_array_equal(base[0],new[0]); np.testing.assert_array_equal(base[2],new[2]); assert len(new[3])==2
    indices=set(new[3].model_index); assert set(np.flatnonzero(base[1]!=new[1]))==indices
    s['prior_sd']=np.sqrt(s.pop('priorvar')); f['prior_sd']=np.sqrt(f.pop('priorvar'))
    sd=construct(case,s,f)
    for x,y in zip(new[:3],sd[:3]): np.testing.assert_array_equal(x,y)


def test_missing_inputs(case):
    s,f=controlled_inputs(case); index=s.priorvar.first_valid_index(); s.loc[index,'quantity']=np.nan
    omitted=s.drop(index=index); base=construct(case,omitted,f); changed=construct(case,s,f)
    np.testing.assert_array_equal(base[0],changed[0]); np.testing.assert_array_equal(base[2],changed[2]); assert set(np.flatnonzero(base[1]!=changed[1]))=={int(s.loc[index,'Processnumber'])}
    s.loc[index,'priorvar']=np.nan
    for x,y in zip(base[:3],construct(case,s,f)[:3]): np.testing.assert_array_equal(x,y)


def test_wood_original_demo():
    c=load_case('global-wood'); mu,v,t,r=construct(c); old=load_module(c['directory']/'uncertaintyinput.py','old_wood_uncertainty'); base=c['baseline'](c['sp'].copy(),c['fp'].copy(),c['available'].copy(),c['m'],c['N']); oldv,_=old.applypriorsd(c['sp'],c['fp'],base[1],c['m']); np.testing.assert_array_equal(v,oldv); assert set(r.model_index)=={1,71}; assert v[1]==625 and v[71]==4; ratio,report=old.defineratiosd(c['ratios']); assert ratio[0]==.02; assert len(np.flatnonzero(ratio!=np.maximum(.1*c['ratios'].ratio,.01)))==1


def test_wood_no_valid_flow_quantity():
    c=load_case('global-wood'); s,f=plain(c); f['quantity']=np.nan
    with pytest.raises(ValueError,match='Baseline prior is invalid'): construct(c,s,f)


def test_missing_flow_quantity(case):
    s,f=controlled_inputs(case); index=f.priorvar.first_valid_index(); f.loc[index,'quantity']=np.nan
    omitted=f.drop(index=index); base=construct(case,s,omitted); changed=construct(case,s,f)
    np.testing.assert_array_equal(base[0],changed[0]); np.testing.assert_array_equal(base[2],changed[2]); assert set(np.flatnonzero(base[1]!=changed[1]))=={case['m']+int(f.loc[index,'Flownumberfrom'])*case['m']+int(f.loc[index,'Flownumberto'])}
    f.loc[index,'priorvar']=np.nan
    for x,y in zip(base[:3],construct(case,s,f)[:3]): np.testing.assert_array_equal(x,y)


def test_individual_mode_uses_input_files(case, monkeypatch, tmp_path):
    import shutil
    import examples.workflow as workflow
    from run_example import prepare

    directory = tmp_path / case['case']
    shutil.copytree(case['directory'], directory)
    if case['case'] == 'aluminium':
        path = directory / 'data/aluminiumstocksprior_individual.txt'
        stocks = pd.read_csv(path)
        stocks.loc[stocks['Processnumber'] == 19, 'priorvar'] = 900.0
        stocks.to_csv(path, index=False)
        index, field = 19, 'priorvar'
    else:
        path = directory / 'data/input-global-uncertainty-demo.xlsx'
        from openpyxl import load_workbook
        workbook = load_workbook(path)
        sheet = workbook['changesinstocks-prior-input']
        columns = {cell.value: cell.column for cell in sheet[1]}
        for row in range(2, sheet.max_row + 1):
            if str(sheet.cell(row, columns['Processnumber']).value) == '1':
                sheet.cell(row, columns['prior_sd'], 30.0)
        workbook.save(path)
        index, field = 1, 'prior_sd'
    monkeypatch.setattr(workflow, 'ROOT', tmp_path)
    _, (_, variance, _), report = prepare(case['case'], 'individual')
    assert len(report) == 2
    assert variance[index] == 900.0
    assert report.set_index('model_index').loc[index, 'input_field'] == field
    _, baseline, baseline_report = prepare(case['case'], 'baseline')
    _, compatible, compatible_report = prepare(case['case'], 'compatibility')
    assert baseline_report.empty and compatible_report.empty
    for x, y in zip(baseline, compatible):
        np.testing.assert_array_equal(x, y)

def test_aluminium_original_prior_files():
    c = load_case('aluminium')
    original = load_case('aluminium', original_priors=True)
    for key in ('sp', 'fp'):
        pd.testing.assert_frame_equal(c[key].drop(columns='priorvar'), original[key])
    assert construct(original)[3].empty
    assert set(construct(c)[3].model_index) == {19, 465}
