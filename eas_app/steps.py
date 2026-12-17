"""Project each scientific stage into separately saved, report-ready EAS subtasks."""
from __future__ import annotations
import json, shutil
from pathlib import Path
import numpy as np
from .config import Settings
from .artifacts import json_save, csv_save, update_manifest


def _save(settings,part,number,slug,data,assets=()):
    dest=settings.group(part,f'{number.replace(".","_")}_{slug}')
    out=[json_save(dest/'metrics.json',data)]
    for src in assets:
        src=Path(src)
        if not src.exists():continue
        target=dest/src.name
        if src.resolve()!=target.resolve():shutil.copy2(src,target)
        out.append(target)
        if src.suffix=='.png' and src.with_suffix('.pdf').exists():
            target2=dest/src.with_suffix('.pdf').name
            shutil.copy2(src.with_suffix('.pdf'),target2);out.append(target2)
        if src.suffix=='.png' and src.with_suffix('.caption.txt').exists():
            target3=dest/src.with_suffix('.caption.txt').name
            shutil.copy2(src.with_suffix('.caption.txt'),target3);out.append(target3)
    update_manifest(settings,part,number,out,notes='Derived from actual group computation, not synthetic data.')
    return dest


def split_part2(settings:Settings):
    root=settings.group('part2');p=root/'part2_metrics.json'
    if not p.exists():return
    m=json.loads(p.read_text('utf-8'))
    _save(settings,'part2','2.1','physics_model',
          {'equation_chamber':'tau_c dc/dt=cin(t-td)-cch','tau_chamber_s':12,
           'equation_mox':'tau_+/- dy/dt=g0+beta ln(1+kX cX+kE cE)-y',
           'checkpoint':str(root/'mox_parameters.pt'),
           'parameters':{k:m[k] for k in ('g0','kX','kE','beta','tau_up','tau_down')}},
           [root/'mox_parameters.pt'])
    _save(settings,'part2','2.2','multiple_shooting',
          {'train_experiment':m['experiment'],'channels':m['channels'],
           'excluded_channels':m['excluded_channels']},[root/'sensor_parameters_and_r2.csv'])
    _save(settings,'part2','2.3','r2_metrics',
          {'channels':m['channels'],'r2_train':m['r2_train'],
           'r2_test':m['r2_test'],'free_run_reset_s':1000},[root/'sensor_parameters_and_r2.csv'])
    _save(settings,'part2','2.4','ablation',m['ablation'])
    _save(settings,'part2','2.5','model_vs_measured',
          {'test_scores':m['r2_test'],'figure':'part2_measured_vs_simulated.png'},
           [root/'part2_measured_vs_simulated.png'])


def split_part3(settings:Settings):
    root=settings.group('part3');p=root/'part3_results.json'
    if not p.exists():return
    m=json.loads(p.read_text('utf-8'))
    pairs={k:v for k,v in m.items() if not k.startswith('_') and k!='physics_only'}
    _save(settings,'part3','3.1','residual',
          {'method':'InverseNet: multi-sensor windows, physics residual Eq5',
           'physics_parameters':'../part2/mox_parameters.pt',
           'loss':'L_data + lambda * mean((residual/sigma_train)^2)',
           'test_residual_regularization':False,'label_blocks_s':200})
    _save(settings,'part3','3.2','training_grid',
          {'grid':pairs,'metadata':m.get('_metadata',{})},[root/'label_lambda_grid.csv'])
    data_only={k:v for k,v in pairs.items() if k.endswith('_0')}
    _save(settings,'part3','3.3','baselines',
          {'physics_only':m.get('physics_only'),'data_only':data_only})
    _save(settings,'part3','3.4','test_metrics',
          {'rmse_ppm_r2_lag':{k:{field:v[field] for field in ('rmse_ppm','rmse_std_ppm','r2','lag_s')}
            for k,v in pairs.items()}},[root/'label_lambda_grid.csv'])
    _save(settings,'part3','3.5','heatmap_prediction',
          {'metric':'RMSE normalized by per-gas concentration scale',
           'figure':'part3_rmse_heatmap.png',
           'prediction_plot':'part3_true_vs_predicted.png'},
          [root/'part3_rmse_heatmap.png',root/'part3_true_vs_predicted.png',root/'prediction_1200s.csv'])
    gains={}
    for label in ('1','0.1','0.03'):
        base=pairs.get(f'{label}_0')
        if not base:continue
        baseline=np.asarray(base['rmse_ppm'],dtype=float)
        gains[label]={}
        for key,item in pairs.items():
            if key.startswith(label+'_') and key!=f'{label}_0':
                gains[label][key]={'rmse_difference_vs_data_only_ppm':
                                    (np.asarray(item['rmse_ppm'])-baseline).tolist(),
                                    'negative_means_physics_helped':True}
    _save(settings,'part3','3.6','physics_discussion',
          {'comparisons':gains,'warning':'Numerical comparisons do not establish causal mechanism. Discuss model error from Part 2 and label scarcity.'})


def split_part4(settings:Settings):
    root=settings.group('part4')
    pp=root/'part4_preprocessing.json'
    if pp.exists():
        _save(settings,'part4','4.1','anti_alias_5hz',
              json.loads(pp.read_text('utf-8')),[root/'part4_input_5hz.png'])
    res=root/'part4_results.json'
    if not res.exists():return
    m=json.loads(res.read_text('utf-8'))
    samples={k:v for k,v in m.items() if not k.startswith('_')}
    figfit=list(root.glob('part4_exp*_latent_and_fit.png'))
    figfreq=list(root.glob('part4_exp*_frequency_validation.png'))
    _save(settings,'part4','4.2','autograd_model',
          {'models':{k:{'exp':v['exp'],'iterations':v['iterations']} for k,v in samples.items()},
           'residual':'tau_i * torch.autograd.grad(y_i, t) - (K_i u - y_i)'},figfit)
    _save(settings,'part4','4.3','constraints',
          {'K1_fixed_to_1':True,'u_nonnegative_softplus':True,
           'tau_min_s':m.get('_metadata',{}).get('tau_min_s',1.),
           'impact':'Lower bound prevents unphysical zero time constants; nonuniqueness remains.'})
    _save(settings,'part4','4.4','latent_signal',
          {'samples':{k:{'tau':v['tau'],'K':v['K']} for k,v in samples.items()}},figfit)
    _save(settings,'part4','4.5','frequency_validation',
          {'samples':{k:{'fb':v['fb'],'ratio_measured':v['ratio_measured'],
             'ratio_theory':v['ratio_theory']} for k,v in samples.items()},
           'phase_limit':'When 2π fb τ≫1, phase approaches -π/2, becoming insensitive to further τ increases.'},figfreq)
    _save(settings,'part4','4.6','three_classes_stability',
          {'samples':len(samples),'requirement_met':len(samples)>=3,
           'tau_cv':m.get('_metadata',{}).get('tau_coefficient_variation')},
          [root/'part4_tau_stability.csv'])


def split_bonus(settings:Settings):
    root=settings.group('bonus');p=root/'bonus_results.json'
    if not p.exists():return
    m=json.loads(p.read_text('utf-8'))
    _save(settings,'bonus','B.1','ema_tau',{'tau_alpha':m['ema_tau_in_sample_periods'],
         'formula':'tau=-Ts/log(1-alpha); Ts is unknown for the temporal raw signal, values in sample periods.'})
    _save(settings,'bonus','B.2','drift_regression',
          {'per_gas':m['per_gas'],'note':m['note']})
    _save(settings,'bonus','B.3','batch_rmse',
          {'limits':m['potential_failure']},[root/'bonus_rmse_per_batch.csv',root/'bonus_drift_rmse.png'])
