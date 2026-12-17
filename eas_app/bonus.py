"""UCI270 bonus: EMA time constants + supervised per-gas concentration baseline,
and an explicitly exploratory unsupervised batch-shift correction.
"""
from __future__ import annotations
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .config import Settings
from .datasets import load_270
from .artifacts import json_save,csv_save,figure_save,update_manifest

GAS_CLASS={1:'ethanol',2:'ethylene',3:'ammonia',4:'acetaldehyde',5:'acetone',6:'toluene'}

def _ridge(X,y,alpha=2.):
    # Offset not regularized
    A=np.column_stack([np.ones(len(X)),X]);R=np.eye(A.shape[1])*alpha;R[0,0]=0
    return np.linalg.solve(A.T@A+R,A.T@y)

def run(settings:Settings,log=print):
    log('Bonus: reading 10 drift batches from UCI270 ...')
    dat=load_270(settings)
    raw=dat['X'][:,::8].astype(float)  # first feature from each of 16 sensors = deltaR
    X=np.log(np.maximum(np.abs(raw),1e-6))
    batch=dat['batch'];cls=dat['class'];c=np.maximum(dat['concentration'],1e-8)
    train=batch<=2;test=~train
    # Drift correction from unlabeled batch medians ONLY; batch 1 as anchor.
    reference=np.median(X[batch==1],axis=0)
    drift={1:np.zeros(16)}
    for b in range(2,11):
        observed=np.median(X[batch==b],axis=0)
        drift[b]=observed-reference
    # Smooth neighboring batch estimates to regularize slow-changing δ_s(b).
    corr=np.stack([drift[b] for b in range(1,11)])
    smoothed=corr.copy()
    for b in range(1,9):smoothed[b]=(.25*corr[b-1]+.5*corr[b]+.25*corr[b+1])
    Xcorr=X-smoothed[batch-1]
    rows=[];pergas={}
    for gas,name in GAS_CLASS.items():
        training=(cls==gas)&train
        if training.sum()<12:continue
        # data-only ridge ln c ~ log|deltaR| for the known gas class
        beta=_ridge(X[training],np.log(c[training]))
        beta_corr=_ridge(Xcorr[training],np.log(c[training]))
        for b in range(1,11):
            use=(cls==gas)&(batch==b)
            if not use.any():continue
            p0=np.exp(np.clip(np.column_stack([np.ones(use.sum()),X[use]])@beta,-10,12))
            p1=np.exp(np.clip(np.column_stack([np.ones(use.sum()),Xcorr[use]])@beta_corr,-10,12))
            denom=np.maximum(c[use],1e-5)
            err0=float(np.sqrt(np.mean(((p0-c[use])/denom)**2)))
            err1=float(np.sqrt(np.mean(((p1-c[use])/denom)**2)))
            rows.append([name,b,use.sum(),err0,err1])
        pergas[name]={'trained_labels_batches':[1,2],
            'data_only_beta':beta.tolist(),'drift_corrected_beta':beta_corr.tolist()}
    output=settings.group('bonus');files=[]
    csv_save(output/'bonus_rmse_per_batch.csv',
        ['gas','batch','n_samples','rmse_relative_data_only','rmse_relative_drift_corrected'],rows)
    files.append(output/'bonus_rmse_per_batch.csv')
    fig,ax=plt.subplots(figsize=(9,4))
    for gas in ('ethanol','ethylene','ammonia'):
        r=[x for x in rows if x[0]==gas]
        ax.plot([x[1] for x in r],[x[3] for x in r],ls='--',label=f'{gas} data-only')
        ax.plot([x[1] for x in r],[x[4] for x in r],label=f'{gas} drift-corrected')
    ax.set(xlabel='Batch (1–10)',ylabel='Relative RMSE',title='UCI270: exploratory drift correction')
    ax.legend(ncol=2,fontsize=8);ax.grid(alpha=.2)
    files.append(figure_save(fig,output/'bonus_drift_rmse.png'))
    taus={str(alpha):float(-1/np.log1p(-alpha)) for alpha in (.001,.01,.1)}
    results={'ema_tau_in_sample_periods':taus,
        'per_gas':pergas,'n_samples':len(c),
        'trained_only_batches':[1,2],
        'note':'This is exploratory global unlabeled-median shift, NOT the exact per-gas physical decoder δ_s(b) required by the bonus. Class label is assumed known for choosing per-gas regressors; batch3-10 concentrations used ONLY for EVALUATION.',
        'potential_failure':'Unlabeled batch distribution shift is confounded with gas composition/concentration; cannot uniquely identify drift.'}
    files.append(json_save(output/'bonus_results.json',results))
    update_manifest(settings,'bonus','B1_to_B3',files,notes=results['note'])
    return results
