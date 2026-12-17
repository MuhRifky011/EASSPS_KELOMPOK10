"""P1: differentiable MOX system identification + multiple shooting & ablations."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import torch
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .config import Settings
from .part1 import _load_1hz
from .physics import MOXArray, chamber_response,load_mox
from .artifacts import json_save,csv_save,figure_save,update_manifest


def prepare(settings,log=print):
    t,c,s=_load_1hz(settings,log)
    yy=np.log(np.maximum(s,1e-4)).astype('float32')
    train_end=24000. if settings.mode=='full' else min(2400.,float(t[-1])-300)
    tr0=np.searchsorted(t,1200)
    tr1=np.searchsorted(t,train_end)
    valid_start=tr0+int(.8*(tr1-tr0))
    test_start=int(np.searchsorted(t,train_end))
    if tr1-tr0<150 or len(t)-test_start<150:
        raise ValueError('Too little train/test data. Use complete dataset or wider quick preview.')
    mask=np.ones(16,dtype=bool)
    if settings.gas=='CO':mask[1]=False
    return t,c,yy,mask,{'train':(tr0,valid_start),'val':(valid_start,tr1),
                           'test':(test_start,len(t)),'train_end_s':train_end}


def _predict_free(model,c,y,rng,reset_s=1000):
    st,ed=rng;res=[]
    with torch.no_grad():
        for left in range(st,ed,reset_s):
            right=min(left+reset_s,ed)
            if right<=left:continue
            xx=torch.from_numpy(c[left:right].astype('float32'))
            initial=torch.from_numpy(y[left].astype('float32'))
            pred=model.simulate(xx,initial).cpu().numpy()
            res.append(pred)
    return np.concatenate(res,axis=0)


def _r2_per_channel(truth,pred):
    err=np.sum((truth-pred)**2,axis=0)
    std=np.sum((truth-np.mean(truth,axis=0))**2,axis=0)
    return 1-err/np.maximum(std,1e-9)


def fit(settings:Settings,*,symmetric=False,with_chamber=True,W=32,
        epochs=None,log=print,seed=2026):
    torch.manual_seed(seed);rng=np.random.default_rng(seed)
    t,c,y,mask,splits=prepare(settings,log)
    cham=chamber_response(c,ts=1.,tau_c=12.,delay_s=0.,enabled=with_chamber)
    init=np.median(y[splits['train'][0]:splits['train'][0]+50],axis=0)
    model=MOXArray(16,init_logG=init,symmetric=symmetric,tau_min=1.)
    opt=torch.optim.Adam(model.parameters(),lr=.025)
    a,b=splits['train'];a=max(a,1)
    usable=max(b-a-W-3,1)
    if epochs is None: epochs=60 if settings.mode=='quick' else 320
    for it in range(epochs):
        starts=rng.integers(a,max(a+1,b-W),size=(4 if settings.mode=='quick' else 8))
        opt.zero_grad();losses=[]
        for start in starts:
            end=min(int(start)+W,b)
            cc=torch.from_numpy(cham[start:end].astype('float32'))
            target=torch.from_numpy(y[start:end].astype('float32'))
            pred=model.simulate(cc,target[0])
            losses.append(((pred[:,mask]-target[:,mask])**2).mean())
        loss=torch.stack(losses).mean()
        loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),4.0);opt.step()
        if it%max(1,epochs//5)==0:log(f'Part2 train {it+1}/{epochs}, loss={loss.item():.5f}')
    score={}
    preds={}
    for key in ('train','val','test'):
        truth=y[splits[key][0]:splits[key][1]]
        pred=_predict_free(model,cham,y,splits[key],reset_s=1000)
        preds[key]=pred
        score[key]=_r2_per_channel(truth,pred).tolist()
    return model,score,preds,dict(t=t,c=c,yy=y,mask=mask,splits=splits,train_end_s=splits['train_end_s'],
                                  with_chamber=with_chamber,symmetric=symmetric,W=W,epochs=epochs)


def run(settings:Settings,log=print):
    out=settings.group('part2');files=[]
    log('Part2 P1: fit main model (asymmetric tau, chamber)...')
    model,score,preds,pack=fit(settings,log=log)
    t=pack['t'];y=pack['yy'];mask=pack['mask'];splits=pack['splits']
    checkpoint=out/'mox_parameters.pt'
    torch.save({'state_dict':model.state_dict(),'init_logG':pack['yy'][splits['train'][0]].tolist(),
                'symmetric':False,'tau_min':1.,'gas':settings.gas,
                'model':'MOXArray','trained_on':settings.mode},checkpoint)
    files.append(checkpoint)
    log('Part2 P1: ablations (symmetric, no-chamber, alternate W)...')
    ablations={};base_w=32
    for key,args in [('symmetric',{'symmetric':True}),('no_chamber',{'with_chamber':False}),
                     ('W',{'W':64})]:
        m,s,p,x=fit(settings,epochs=(25 if settings.mode=='quick' else 120),log=lambda x:None,**args)
        ablations[key]={'r2_test_mean_valid_sensors':float(np.mean(np.asarray(s['test'])[mask])),
                        'r2_test':s['test'],'config':args}
    export=model.export();train=score['train'];test=score['test']
    metrics={'channels':list(range(1,17)),'r2_train':train,'r2_test':test,
      'tau_up':export['tau_up'],'tau_down':export['tau_down'],
      'beta':export['beta'],'g0':export['g0'],'kX':export['kX'],'kE':export['kE'],
      'ablation':ablations,'excluded_channels':([2] if settings.gas=='CO' else []),
      'experiment':{'train_interval_s':[1200,pack['train_end_s']],
                    'test_interval_s':[pack['train_end_s'],float(t[-1])],
                    'mode':settings.mode,'epochs_main':pack['epochs'],
                    'free_run_reset_s':1000,'W_main_s':base_w}}
    files.append(json_save(out/'part2_metrics.json',metrics))
    csv_save(out/'sensor_parameters_and_r2.csv',
             ['channel','r2_train','r2_test','tau_up','tau_down','beta','g0','kx','ke'],
             [[j+1,train[j],test[j],export['tau_up'][j],export['tau_down'][j],export['beta'][j],
               export['g0'][j],export['kX'][j],export['kE'][j]] for j in range(16)])
    files.append(out/'sensor_parameters_and_r2.csv')
    start,end=splits['test'];count=min(1000,end-start);tt=t[start:start+count]
    fig,ax=plt.subplots(figsize=(10,4))
    for j in (0,3,8):
        ax.plot(tt,y[start:start+count,j],alpha=.5,label=f'Ch{j+1} measured')
        ax.plot(tt,preds['test'][:count,j],ls='--',label=f'Ch{j+1} modeled')
    ax.set(xlabel='Time (s)',ylabel='ln conductance',title='Part2 P1 test: 1000 s free-run')
    ax.legend(ncol=3,fontsize=8);ax.grid(alpha=.2)
    files.append(figure_save(fig,out/'part2_measured_vs_simulated.png'))
    update_manifest(settings,'part2','2_1_to_2_5',files,notes='Quick mode trains on a shortened interval, not a full assessment.')
    return metrics
