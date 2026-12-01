import numpy as np
import matplotlib.pyplot as plt
import arviz as az
from pathlib import Path

def _get_ppc_array(pp, var_name):
    """Fetch one observed posterior-predictive variable from dict or InferenceData."""
    if hasattr(pp, "posterior_predictive"):
        group = pp.posterior_predictive
        if var_name in group:
            return np.asarray(group[var_name].values)
        available = list(getattr(group, "data_vars", []))
        raise KeyError(
            f"Posterior predictive variable '{var_name}' is missing from "
            f"InferenceData.posterior_predictive. Available variables: {available}"
        )

    if var_name in pp:
        return np.asarray(pp[var_name])

    available = list(pp.keys()) if hasattr(pp, "keys") else []
    raise KeyError(
        f"Posterior predictive variable '{var_name}' is missing from posterior_pred "
        f"dict. Available variables: {available}"
    )

def _flatten_ppc(arr):
    """Unify PPC arrays to (samples_total, observations)."""
    arr = np.asarray(arr)
    if arr.ndim == 3:            # (chains, draws, observations)
        c, d, n = arr.shape
        return arr.reshape(c * d, n)
    if arr.ndim == 2:            # (samples, observations)
        return arr
    if arr.ndim == 1:            # one posterior predictive draw
        return arr[None, :]
    raise ValueError(f"PPC array ndim={arr.ndim} not supported")

def _pvals_from_ppc(pp_flat, observed_vec):
    """Compute one-sided p-values P(y_rep > y) per observation column."""
    _, n_obs = pp_flat.shape
    obs = np.asarray(observed_vec).reshape(1, n_obs)
    return (pp_flat > obs).mean(axis=0)

def _hdi_from_ppc(pp_flat, prob=0.95):
    """Compute a true ArviZ HDI per observation column."""
    import xarray as xr

    pp_da = xr.DataArray(
        np.asarray(pp_flat)[None, :, :],
        dims=("chain", "draw", "obs"),
        name="ppc",
    )
    hdi = np.asarray(az.hdi(pp_da, hdi_prob=prob)["ppc"])
    expected_shape = (pp_flat.shape[1], 2)
    assert hdi.shape == expected_shape, (
        f"HDI shape mismatch: got {hdi.shape}, expected {expected_shape}"
    )
    return hdi

def filelabeler(useratiodata):
    if useratiodata==1:
        scenario='scenarioB'
    if useratiodata!=1:
        scenario='scenarioA'
    return scenario

def _posteriorchecks_dir(countrylabel, useratiodata, output_base_dir=None):
    if output_base_dir is None:
        return Path("results") / countrylabel / ("posteriorchecks" + filelabeler(useratiodata))
    return Path(output_base_dir) / ("posteriorchecks" + filelabeler(useratiodata))

def ppplots(posterior_pred, datavector, stockindex, flowindex, CoMindex, useratiodata, countrylabel, output_base_dir=None):
    """
    Function for producing posterior predictive plots, for change in stock, flow data and
    conservation of mass (CoM) conditions. Robust to PyMC PPC shapes.

    Arguments:
        posterior_pred : dict or ArviZ InferenceData (posterior_predictive group)
        datavector     : full data vector (1D)
        stockindex     : indices of stock observations in datavector
        flowindex      : indices of flow observations in datavector
        CoMindex       : indices of CoM constraints in datavector
        useratiodata   : scenario flag (for filenames)
        countrylabel   : label for output paths
    """
    import numpy as np
    import matplotlib.pyplot as plt

    plt.rcParams.update({'font.size': 18})
    posteriorchecks_dir = _posteriorchecks_dir(countrylabel, useratiodata, output_base_dir)
    posteriorchecks_dir.mkdir(parents=True, exist_ok=True)

    # fetch & flatten
    stock_raw = _get_ppc_array(posterior_pred, "stockdata")
    flow_raw  = _get_ppc_array(posterior_pred, "flowdata")
    com_raw   = _get_ppc_array(posterior_pred, "CoM")

    stock_pp = _flatten_ppc(stock_raw)    # (S, N_stock)
    flow_pp  = _flatten_ppc(flow_raw)     # (S, N_flow)
    com_pp   = _flatten_ppc(com_raw)      # (S, N_com)

    y_stock = np.asarray(datavector[stockindex])
    y_flow  = np.asarray(datavector[flowindex])
    y_com   = np.asarray(datavector[CoMindex])

    # sanity checks
    assert stock_pp.shape[1] == y_stock.size, f"stock obs mismatch: PPC N={stock_pp.shape[1]} vs y N={y_stock.size}"
    assert flow_pp.shape[1]  == y_flow.size,  f"flow obs mismatch:  PPC N={flow_pp.shape[1]}  vs y N={y_flow.size}"
    assert com_pp.shape[1]   == y_com.size,   f"CoM obs mismatch:   PPC N={com_pp.shape[1]}   vs y N={y_com.size}"

    # p-values (vectorized)
    p_stock = _pvals_from_ppc(stock_pp, y_stock)
    p_flow  = _pvals_from_ppc(flow_pp,  y_flow)
    p_com   = _pvals_from_ppc(com_pp,   y_com)

    # plot p-values
    plt.figure()
    plt.stem(np.arange(p_stock.size), p_stock, basefmt=" ")
    plt.ylabel('p value'); plt.title('Stock data p values'); plt.xticks([])
    plt.savefig(posteriorchecks_dir / ('stockpvalues' + filelabeler(useratiodata) + '.pdf'), bbox_inches="tight")
    plt.show()

    plt.figure()
    plt.stem(np.arange(p_flow.size), p_flow, basefmt=" ")
    plt.ylabel('p value'); plt.title('Flow data p values'); plt.xticks([])
    plt.savefig(posteriorchecks_dir / ('flowpvalues' + filelabeler(useratiodata) + '.pdf'), bbox_inches="tight")
    plt.show()

    plt.figure()
    plt.stem(np.arange(p_com.size), p_com, basefmt=" ")
    plt.ylabel('p value'); plt.title('CoM p values'); plt.xticks([])
    plt.savefig(posteriorchecks_dir / ('CoMpvalues' + filelabeler(useratiodata) + '.pdf'), bbox_inches="tight")
    plt.show()

    # 95% HDI & coverage
    stock_hdi = _hdi_from_ppc(stock_pp, prob=0.95)   # (N_stock, 2)
    flow_hdi  = _hdi_from_ppc(flow_pp,  prob=0.95)   # (N_flow,  2)
    com_hdi   = _hdi_from_ppc(com_pp,   prob=0.95)   # (N_com,   2)

    # coverage checks
    chk_stock = (stock_hdi[:, 0] <= y_stock) & (y_stock <= stock_hdi[:, 1])
    chk_flow  = (flow_hdi[:, 0]  <= y_flow)  & (y_flow  <= flow_hdi[:, 1])
    chk_com   = (com_hdi[:, 0]   <= y_com)   & (y_com   <= com_hdi[:, 1])

    # pretty prints
    print('check stock data coverage')
    print(np.hstack((stock_hdi, y_stock.reshape(-1, 1), chk_stock.reshape(-1, 1))))

    print('check flow data coverage')
    print(np.hstack((flow_hdi, y_flow.reshape(-1, 1), chk_flow.reshape(-1, 1))))

    print('check CoM coverage')
    print(np.hstack((com_hdi, y_com.reshape(-1, 1), chk_com.reshape(-1, 1))))

    # HDI whisker plots
    # Stocks
    plt.figure()
    plt.plot(stock_hdi[:, 0], linestyle='None', marker='_', color='red')
    plt.plot(stock_hdi[:, 1], linestyle='None', marker='_', color='red')
    plt.plot(y_stock, linestyle='None', marker='.')
    plt.plot((range(stock_hdi.shape[0]), range(stock_hdi.shape[0])),
             (stock_hdi[:, 0], stock_hdi[:, 1]), color='black', linewidth=0.5)
    plt.title('Stock data 95% HDI of PPD'); plt.xticks([])
    plt.savefig(posteriorchecks_dir / ('stockpredictivehdi' + filelabeler(useratiodata) + '.pdf'), bbox_inches="tight")
    plt.show()

    # Flows
    plt.figure()
    plt.plot(flow_hdi[:, 0], linestyle='None', marker='_', color='red')
    plt.plot(flow_hdi[:, 1], linestyle='None', marker='_', color='red')
    plt.plot(y_flow, linestyle='None', marker='.')
    plt.plot((range(flow_hdi.shape[0]), range(flow_hdi.shape[0])),
             (flow_hdi[:, 0], flow_hdi[:, 1]), color='black', linewidth=0.5)
    plt.title('Flow data 95% HDI of PPD'); plt.xticks([])
    plt.savefig(posteriorchecks_dir / ('flowpredictivehdi' + filelabeler(useratiodata) + '.pdf'), bbox_inches="tight")
    plt.show()

    # CoM
    plt.figure()
    plt.plot(com_hdi[:, 0], linestyle='None', marker='_', color='red')
    plt.plot(com_hdi[:, 1], linestyle='None', marker='_', color='red')
    plt.plot(y_com, linestyle='None', marker='.')
    plt.plot((range(com_hdi.shape[0]), range(com_hdi.shape[0])),
             (com_hdi[:, 0], com_hdi[:, 1]), color='black', linewidth=0.5)
    plt.title('CoM 95% HDI of PPD'); plt.xticks([])
    plt.savefig(posteriorchecks_dir / ('CoMpredictivehdi' + filelabeler(useratiodata) + '.pdf'), bbox_inches="tight")
    plt.show()

def ppplotsratiodata(posterior_pred, ratiovector, useratiodata, countrylabel, output_base_dir=None):
    """
    Posterior predictive checks for ratio data.
    Works with PyMC PPC outputs (dict or InferenceData) and arbitrary shapes.
    """
    import numpy as np
    import matplotlib.pyplot as plt

    plt.rcParams.update({'font.size': 18})
    posteriorchecks_dir = _posteriorchecks_dir(countrylabel, useratiodata, output_base_dir)
    posteriorchecks_dir.mkdir(parents=True, exist_ok=True)

    # fetch & flatten ratio PPC
    ratio_raw = _get_ppc_array(posterior_pred, "ratiodata")
    ratio_pp = _flatten_ppc(ratio_raw)  # (S, N_ratio)

    y_ratio = np.asarray(ratiovector)
    if y_ratio.ndim != 1:
        y_ratio = y_ratio.ravel()

    # sanity check
    assert ratio_pp.shape[1] == y_ratio.size, \
        f"ratio obs mismatch: PPC N={ratio_pp.shape[1]} vs y N={y_ratio.size}"

    # p-values
    p_ratio = _pvals_from_ppc(ratio_pp, y_ratio)

    plt.figure()
    plt.stem(np.arange(p_ratio.size), p_ratio, basefmt=" ")
    plt.ylabel('p value'); plt.title('ratio data p values'); plt.xticks([])
    plt.savefig(
        posteriorchecks_dir / f'ratiopvalues{filelabeler(useratiodata)}.pdf',
        bbox_inches="tight"
    )
    plt.show()

    # 95% HDI & coverage
    ratio_hdi = _hdi_from_ppc(ratio_pp, prob=0.95)  # (N_ratio, 2)
    coverage  = (ratio_hdi[:, 0] <= y_ratio) & (y_ratio <= ratio_hdi[:, 1])

    print('check ratio data coverage')
    print(np.hstack((ratio_hdi, y_ratio.reshape(-1, 1), coverage.reshape(-1, 1))))

    # whisker plot
    plt.figure()
    plt.plot(ratio_hdi[:, 0], linestyle='None', marker='_', color='red')
    plt.plot(ratio_hdi[:, 1], linestyle='None', marker='_', color='red')
    plt.plot(y_ratio, linestyle='None', marker='.')
    plt.plot(
        (range(ratio_hdi.shape[0]), range(ratio_hdi.shape[0])),
        (ratio_hdi[:, 0], ratio_hdi[:, 1]),
        color='black', linewidth=0.5
    )
    plt.title('ratio data 95% HDI of PPD'); plt.xticks([])
    plt.savefig(
        posteriorchecks_dir / f'ratiopredictivehdi{filelabeler(useratiodata)}.pdf',
        bbox_inches="tight"
    )
    plt.show()


def top10hdi(trace,processnamesdict,availablechildstocksandflows,useratiodata,m,countrylabel, output_base_dir=None):

    """
    Function for plotting the top 10 variables with the widest highest density interval width

    Arguments:
        trace: samples from the posterior distribution
        processnamesdict: dictionary of stock and flow names to label the graphs
        availablechildstocksandflows: list of indices to denote flow and change in stock variables that are non zero in the system
        userratiodata: whether to use ratio data, to split scenario A and B
        m: number of processes

    """

    ci_95 = az.hdi(trace, hdi_prob=0.95)
    ci_95_juststocks = az.hdi(trace['posterior'].stocks, hdi_prob=0.95)
    ci_95_justflows = az.hdi(trace['posterior'].flows, hdi_prob=0.95)

    ci_95_juststocks_length = ci_95_juststocks['stocks'][:, 1] - ci_95_juststocks['stocks'][:, 0]
    ci_95_justflows_length = ci_95_justflows['flows'][:, 1] - ci_95_justflows['flows'][:, 0]
    ci_95_length = np.hstack((ci_95_juststocks_length, ci_95_justflows_length))

    plt.rcParams.update({'font.size': 10})
    posteriorchecks_dir = _posteriorchecks_dir(countrylabel, useratiodata, output_base_dir)
    posteriorchecks_dir.mkdir(parents=True, exist_ok=True)

    posteriorhdilargesttosmallest = np.array(ci_95_length).argsort().tolist()[::-1]


    processnamesdict1 = processnamesdict
    processnamesdict1['-1'] = 'Stock'

    quotient4 = [[i // m - 1, i % m] for i in np.array(availablechildstocksandflows)[posteriorhdilargesttosmallest]]

    def conj(x):
        if x=='-1':
            ans='of'
        else:
            ans='to'
        return ans

    quotient4names = [processnamesdict1[str(i // m - 1)] +' '+conj(str(i // m - 1))+' '+processnamesdict1[str(i % m)] for i in
                      np.array(availablechildstocksandflows)[posteriorhdilargesttosmallest]]

    #plot top 10 posterior 95% HDI lengths
    plt.figure()
    plt.plot(quotient4names[0:10], ci_95_length[posteriorhdilargesttosmallest][0:10])
    plt.xticks(rotation=90)
    plt.title('Top 10 95% HDI lengths of marginal posterior distributions')
    plt.ylabel('HDI length')
    plt.savefig(posteriorchecks_dir / ('top10largesthdi' + filelabeler(useratiodata) + '.pdf'),
                bbox_inches="tight")
    plt.show()

    return ci_95_length
