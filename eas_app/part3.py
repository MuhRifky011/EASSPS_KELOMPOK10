"""P2 inverse concentration estimator: 200-s labeled blocks, physics regularization,
45-configuration grid for full mode and physically inverted baseline.
"""
from __future__ import annotations
from pathlib import Path
import json, math
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .config import Settings
from .part2 import prepare
from .physics import load_mox
from .dsp import sg_derivative,cross_lag
from .artifacts import json_save,csv_save,figure_save,update_manifest

class InverseNet(nn.Module):
    def __init__(self,inputs=16,H=3):
        super().__init__()
        self.net=nn.Sequential(nn.Linear(inputs*(2*H+1),64),nn.Tanh(),
                        nn.Linear(64,64),nn.Tanh(),nn.Linear(64,2))
    def forward(self,x):
        return torch.sigmoid(self.net(x))


def _windows(Y,mu,sd,H=3):
    y=np.pad((Y-mu)/sd,((H,H),(0,0)),mode='edge')
    return np.stack([y[i:i+2*H+1].reshape(-1) for i in range(len(Y))]).astype('float32')


def _pick_label_blocks(start,end,fraction,rng,block=200):
    """Select full contiguous 200-second blocks; no random independent labeled points."""
    available=np.arange(start,end-block+1,block,dtype=int)
    if fraction==1.:return np.arange(start,end,dtype=int)
    if not len(available):raise ValueError('Training section too short for 200-s blocks')
    wanted=max(1,round(fraction*(end-start)/block))
    starts=rng.choice(available,size=min(wanted,len(available)),replace=False)
    return np.concatenate([np.arange(i,i+block,dtype=int) for i in starts])


def _metric(y,yp,fs=1.):
    err=np.sqrt(np.mean((y-yp)**2,axis=0))
    r2=1-np.sum((y-yp)**2,axis=0)/np.maximum(np.sum((y-y.mean(axis=0))**2,axis=0),1e-8)
    lags=[cross_lag(y[:,i],yp[:,i],fs=fs,max_lag_s=100)[0] for i in range(2)]
    return {'rmse_ppm':err.tolist(),'r2':r2.tolist(),'lag_s':lags}


def _physics_only(mox,Y,dy,scales,mask,steps=80):
    """Directly minimize sum_i r_i² per point without neural network (projected by sigmoid)."""
    device='cpu'; out=[];mox.eval()
    for j in range(0,len(Y),2048):
        yy=torch.from_numpy(Y[j:j+2048]);dd=torch.from_numpy(dy[j:j+2048]);
        free=torch.zeros(len(yy),2,requires_grad=True)
        opt=torch.optim.Adam([free],lr=.14)
        for it in range(steps):
            opt.zero_grad()
            c=torch.sigmoid(free)*torch.tensor(scales,dtype=torch.float32)
            residual=mox.residual(yy,dd,c)
            loss=(residual[:,mask]**2).mean()
            loss.backward();opt.step()
        out.append((torch.sigmoid(free).detach().numpy()*scales).astype('float32'))
    return np.concatenate(out)


def train_one(settings,net_data,mox,frac,lam,seed,iterations,log=print):
    torch.manual_seed(seed);rng=np.random.default_rng(seed)
    X,Y,dy,C,splits,mask,scales,norm=net_data
    a,b=splits['train'];v1,v2=splits['val']
    labeled=_pick_label_blocks(a,b,frac,rng)
    model=InverseNet()
    optim=torch.optim.Adam(model.parameters(),lr=1e-3)
    mu,sd=norm
    tx=torch.from_numpy(X);tc=torch.from_numpy(C/scales)
    ty=torch.from_numpy(Y);td=torch.from_numpy(dy)
    # independent per-sensor scale for physics residual: do not use test data.
    residual_scale=torch.from_numpy(np.maximum(np.std(dy[a:b],axis=0),.002).astype('float32'))
    target_scale=torch.from_numpy(scales.astype('float32'))
    best=float('inf');saved=None;bad=0
    for epoch in range(iterations):
        li=rng.choice(labeled,size=min(128,len(labeled)),replace=True)
        ui=rng.integers(a,b,size=128)
        optim.zero_grad()
        pred=model(tx[li]);data_loss=((pred-tc[li])**2).mean()
        if lam>0:
            phys_pred=model(tx[ui])*target_scale
            residual=mox.residual(ty[ui],td[ui],phys_pred)/residual_scale
            phy_loss=(residual[:,mask]**2).mean()
        else:phy_loss=torch.tensor(0.)
        total=data_loss+float(lam)*phy_loss
        total.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),5.);optim.step()
        if epoch%10==0 or epoch==iterations-1:
            model.eval()
            with torch.no_grad():
                valind=np.arange(v1,v2,2)
                vp=model(tx[valind]);val=float(((vp-tc[valind])**2).mean())
            model.train()
            if val<best-1e-6:
                best=val;saved={k:v.detach().cpu().clone() for k,v in model.state_dict().items()};bad=0
            else:bad+=1
            if bad>=8:break
    if saved:model.load_state_dict(saved)
    model.eval()
    test=splits['test'];pred=[]
    with torch.no_grad():
        for ix in range(test[0],test[1],2048):
            pred.append(model(tx[ix:min(ix+2048,test[1])]).numpy()*scales)
    y_pred=np.concatenate(pred).astype('float32')
    metric=_metric(C[test[0]:test[1]],y_pred)
    return model,metric,y_pred,{'best_val_mse_normalized':best,
                                 'selected_label_count':int(len(labeled)),
                                 'requested_fraction':float(frac),
                                 'actual_fraction':float(len(labeled)/(b-a)),
                                 'iterations_completed':epoch+1}


def run(settings:Settings,log=print):
    p2=settings.group('part2')/'mox_parameters.pt'
    if not p2.exists():raise FileNotFoundError('Run Part 2 first: physics model checkpoint not found.')
    mox,meta=load_mox(p2)
    for p in mox.parameters():p.requires_grad_(False)
    t,c,y,mask,splits=prepare(settings,log)
    # Replace faulty CO channel in model INPUT only; it is excluded from physical residual.
    y_for_x=y.copy()
    if not mask.all():y_for_x[:,~mask]=np.median(y_for_x[:,mask],axis=1)[:,None]
    a,b=splits['train'];mu=np.mean(y_for_x[a:b],axis=0);sd=np.maximum(np.std(y_for_x[a:b],axis=0),.05)
    X=_windows(y_for_x,mu,sd)
    dy=sg_derivative(y,fs=1.,window=11,poly=3).astype('float32')
    scales=np.array([600.,20.] if settings.gas=='CO' else [300.,20.],dtype='float32')
    data=(X,y.astype('float32'),dy,c.astype('float32'),splits,mask,scales,(mu,sd))
    fractions=[1.,.1,.03]
    lambdas=[0.,.001,.01,.1,1.] if settings.mode=='full' else [0.,.01]
    seeds=[2026,2027,2028] if settings.mode=='full' else [2026]
    epochs=230 if settings.mode=='full' else 65
    result={};details=[];best=(float('inf'),None)
    folder=settings.group('part3');ckpt=folder/'checkpoints';ckpt.mkdir(exist_ok=True)
    test=splits['test'];test_t=t[test[0]:test[1]];truth=c[test[0]:test[1]]
    for fraction in fractions:
        for lam in lambdas:
            records=[]
            for seed in seeds:
                log(f'Part3 label={fraction}, λ={lam}, seed={seed} ...')
                model,metric,pred,info=train_one(settings,data,mox,fraction,lam,seed,epochs)
                record={'seed':seed,**metric,**info}
                records.append(record)
                torch.save({'state_dict':model.state_dict(),'fraction':fraction,'lambda':lam,
                            'seed':seed,'input_mu':mu,'input_sd':sd,'concentration_scales':scales},
                            ckpt/f'frac{fraction:g}_lambda{lam:g}_seed{seed}.pt')
                val=record['best_val_mse_normalized']
                if val<best[0]:best=(val,(fraction,lam,seed,pred.copy()))
            key=f'{fraction:g}_{lam:g}'
            rmean=lambda name:np.mean(np.asarray([x[name] for x in records]),axis=0).tolist()
            rstd=lambda name:np.std(np.asarray([x[name] for x in records]),axis=0,ddof=1).tolist() if len(records)>1 else [None,None]
            result[key]={'rmse_ppm':rmean('rmse_ppm'),'rmse_std_ppm':rstd('rmse_ppm'),
                         'r2':rmean('r2'),'r2_std':rstd('r2'),
                         'lag_s':rmean('lag_s'),'seeds':seeds,
                         'per_seed':records}
            details.append([fraction,lam,*result[key]['rmse_ppm'],*result[key]['r2']])
    log('Part3: computing physics-only baseline by direct residual minimization ...')
    phys_pred=_physics_only(mox,y[test[0]:test[1]].astype('float32'),
                          dy[test[0]:test[1]].astype('float32'),scales,mask,
                          steps=40 if settings.mode=='quick' else 100)
    physics_metric=_metric(truth,phys_pred)
    result['physics_only']=physics_metric
    result['_metadata']={'gas_labels':[settings.gas,'ethylene'],
       'mode':settings.mode,'grid_configurations':len(fractions)*len(lambdas)*len(seeds),
       'all_45_experiments_completed':settings.mode=='full','labeled_block_duration_s':200,
       'physics_residual_on_unlabeled_train':True,'physics_residual_on_test':False,
       'validation_is_last_20_percent_of_train':True,
       'evaluation_target_note':'UCI322 records setpoints, used as concentration reference/proxy; chamber state is unmeasured.'}
    files=[json_save(folder/'part3_results.json',result)]
    csv_save(folder/'label_lambda_grid.csv',
          ['label_fraction','lambda','RMSE_gasX','RMSE_ethylene','R2_gasX','R2_ethylene'],details)
    files.append(folder/'label_lambda_grid.csv')
    # Heatmap: mean RMSE after gas-specific ppm normalization so CO and C2H4 comparable.
    rmse=np.array([[np.mean(np.asarray(result[f'{fr:g}_{la:g}']['rmse_ppm'])/scales)
                for la in lambdas] for fr in fractions])
    fig,ax=plt.subplots(figsize=(8,4))
    im=ax.imshow(rmse,aspect='auto',cmap='viridis')
    ax.set_xticks(range(len(lambdas)),[f'{x:g}' for x in lambdas])
    ax.set_yticks(range(len(fractions)),[f'{x:g}' for x in fractions])
    ax.set(xlabel='Physics weight λ',ylabel='Fraction of labeled training data',
           title='Part3: normalized test RMSE / concentration scale')
    fig.colorbar(im,ax=ax,label='Normalized RMSE')
    files.append(figure_save(fig,folder/'part3_rmse_heatmap.png'))
    if best[1]:
        fraction,lam,seed,pred=best[1]
        n=min(1200,len(test_t)); fig,axes=plt.subplots(2,1,figsize=(11,6),sharex=True)
        for g,ax in enumerate(axes):
            ax.plot(test_t[:n],truth[:n,g],label='Setpoint reference',lw=1.5)
            ax.plot(test_t[:n],pred[:n,g],label='PINN estimate',lw=1.)
            ax.set(ylabel=f'{[settings.gas,"ethylene"][g]} (ppm)');ax.legend();ax.grid(alpha=.2)
        axes[-1].set(xlabel='Time (s)');fig.suptitle('Part3: measured setpoints vs predicted concentrations, 1200 s')
        files.append(figure_save(fig,folder/'part3_true_vs_predicted.png'))
        csv_save(folder/'prediction_1200s.csv',['t_s',f'{settings.gas}_true',
                   'ethylene_true',f'{settings.gas}_pred','ethylene_pred'],
                   np.column_stack([test_t[:n],truth[:n],pred[:n]]))
        files.append(folder/'prediction_1200s.csv')
    update_manifest(settings,'part3','3_1_to_3_6',files,
      notes='Full grid=45 runs. Quick grid=6 runs, not a graded substitute. Selected plot checkpoint by VAL score only.')
    return result
