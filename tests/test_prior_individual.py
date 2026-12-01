import numpy as np
import pandas as pd
import pytest
from prior_individual import definepriors_individual


def baseline(s, f, available, m, N):
    mean = np.ones(N); var = np.full(N, 100.); true = np.full(N, np.nan)
    for i, q in available:
        mean[int(i)] = q; var[int(i)] = 40*q*q; true[int(i)] = q
    for _, row in s.iterrows():
        if row.get('ParentProcess', 0) == 0:
            i = int(row.Processnumber); mean[i] = row.quantity; var[i] = 40*row.quantity**2; true[i] = row.quantity
    for _, row in f.iterrows():
        i = m + int(row.Flownumberfrom)*m + int(row.Flownumberto)
        mean[i] = row.quantity; var[i] = 40*row.quantity**2; true[i] = row.quantity
    return mean, var, true


@pytest.fixture
def inputs():
    return pd.DataFrame({'Processnumber':[0], 'quantity':[2.]}), pd.DataFrame({'Flownumberfrom':[0], 'Flownumberto':[1], 'quantity':[3.]})


def run(s,f,active=(0,1,3),names=None):
    return definepriors_individual(baseline,s,f,np.array([[0,7.]]),2,6,active_indices=active,process_names=names)


@pytest.mark.parametrize('field,value',[('priorvar',4.),('prior_sd',2.)])
def test_override(inputs,field,value):
    s,f=inputs; before=run(s,f); s[field]=value; f[field]=value
    after=run(s,f); np.testing.assert_array_equal(before[0],after[0]); np.testing.assert_array_equal(before[2],after[2]); assert set(np.flatnonzero(before[1]!=after[1]))=={0,3}; assert (after[3].applied_covariance==4).all()


@pytest.mark.parametrize('var',[4.,np.nan])
def test_missing_quantity(inputs,var):
    s,f=inputs; s['quantity']=np.nan; s['priorvar']=var
    mu,v,t,r=run(s,f); assert mu[0]==7 and t[0]==7; assert v[0]==(4 if np.isfinite(var) else 1960)


def test_missing_column_and_blanks(inputs):
    s,f=inputs; s=s.drop(columns='quantity'); s['priorvar']=' 4 '; f['prior_sd']=' '
    assert run(s,f)[1][0]==4


@pytest.mark.parametrize('field,value',[('priorvar',0),('priorvar',-1),('priorvar',np.inf),('priorvar',-np.inf),('priorvar','bad'),('prior_sd',0),('prior_sd',-1),('prior_sd',np.inf),('prior_sd',1e200),('prior_sd',1e-200)])
def test_invalid_uncertainty(inputs,field,value):
    s,f=inputs; s[field]=value
    with pytest.raises(ValueError): run(s,f)


def test_both_fields(inputs):
    s,f=inputs; s['prior_sd']=2.; s['priorvar']=4.; assert run(s,f)[1][0]==4
    s['priorvar']=5.
    with pytest.raises(ValueError,match='disagree'): run(s,f)


@pytest.mark.parametrize('index',[-1,.5,2,np.nan,np.inf])
def test_bad_index(inputs,index):
    s,f=inputs; s['Processnumber']=index
    with pytest.raises(ValueError): run(s,f)


@pytest.mark.parametrize('column',['Flownumberfrom','Flownumberto'])
def test_invalid_flow_endpoint(inputs,column):
    s,f=inputs; f[column]=2
    with pytest.raises(ValueError): run(s,f)


def test_duplicate(inputs):
    s,f=inputs
    with pytest.raises(ValueError,match='Duplicate'): run(pd.concat([s,s]),f)


def test_parent(inputs):
    s,f=inputs; s['ParentProcess']=1; s['priorvar']=4
    with pytest.raises(ValueError,match='Parent'): run(s,f)


def test_inactive(inputs):
    s,f=inputs; f['priorvar']=4
    with pytest.raises(ValueError,match='inactive'): run(s,f,active=(0,))


def test_names(inputs):
    s,f=inputs; s['Process']='wrong'
    with pytest.raises(ValueError,match='does not match'): run(s,f,names={0:'a',1:'b'})


def test_bad_quantity(inputs):
    s,f=inputs; f['quantity']=-2
    with pytest.raises(ValueError,match='non-negative'): run(s,f)


def test_no_mutation(inputs):
    s,f=inputs; s['priorvar']=4; ss,ff=s.copy(),f.copy(); run(s,f); pd.testing.assert_frame_equal(s,ss); pd.testing.assert_frame_equal(f,ff)


def test_bad_baseline(inputs):
    s,f=inputs
    with pytest.raises(ValueError,match='invalid'):
        definepriors_individual(lambda *a: (np.zeros(6),np.zeros(6),np.zeros(6)),s,f,[],2,6,active_indices=[0,3])
