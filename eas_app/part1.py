from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .config import Settings
from .datasets import read_322_preview,load_308,select_308_experiments
from .dsp import (uniform_grid,welch_psd,freq_power_quantile,decimate_fir,freq_response,
                  sg_derivative,zero_phase_butter,fft_spectrum,cross_lag,estimate_transients)
from .artifacts import json_save,csv_save,figure_save,update_manifest

STEPS=['1.1','1.2','1.3','1.4','1.5','1.6']
SLUGS={'1.1':'1_1_uniform_grid','1.2':'1_2_welch_psd','1.3':'1_3_fir_decimation',
       '1.4':'1_4_sg_derivative','1.5':'1_5_step_response','1.6':'1_6_uci308_spectrum'}

def _save_step(settings,step,metrics,files,note=''):
    out=settings.group('part1',SLUGS[step]);path=json_save(out/'metrics.json',metrics)
    files.append(path);update_manifest(settings,'part1',SLUGS[step],files,metrics,note)
    return metrics

def _uniform(settings,log=print):
    p=settings.working/'uci322_uniform_100hz.npz'
    audit=settings.working/'uci322_audit.json'
    if p.exists() and audit.exists():
        with np.load(p) as z:
            return z['t'],z['setpoint'],z['sensor'],json.loads(audit.read_text('utf-8'))
    log('UCI322: membaca ZIP mentah & membuat grid seragam 100 Hz ...')
    t,c,s=read_322_preview(settings)
    # Invalid gas-conductance readings are replaced only for interpolation; CH2 CO dropped in physics.
    stacked=np.concatenate([c,s],axis=1)
    grid,interpolated,stats=uniform_grid(t,stacked,100)
    stats.update({'gas':settings.gas,'preview':settings.mode=='quick',
                  'sensor2_faulty_in_CO':settings.gas=='CO',
                  'warmup_excluded_from_training_before_s':1200})
    np.savez_compressed(p,t=grid,setpoint=interpolated[:,:2],sensor=interpolated[:,2:])
    json_save(audit,stats)
    return grid,interpolated[:,:2],interpolated[:,2:],stats

def _load_1hz(settings,log=print):
    path=settings.working/'uci322_1hz.npz'
    if not path.exists():run(settings,'1.3',log=log)
    with np.load(path) as d:return d['t'],d['setpoint'],d['sensor']

def _figure(t,ys,labels,title,xlab='Waktu (s)',ylab='Respons'):
    fig,ax=plt.subplots(figsize=(9,3.5))
    for sig,lab in zip(ys,labels):ax.plot(t,sig,label=lab,lw=1)
    ax.set(xlabel=xlab,ylabel=ylab,title=title)
    ax.grid(alpha=.2);ax.legend(fontsize=8)
    return fig

def run(settings:Settings,step:str,log=print):
    if step not in STEPS:raise ValueError(f'Unknown Part1 step {step}')
    out=settings.group('part1',SLUGS[step]);files=[]
    if step=='1.1':
        t,c,s,audit=_uniform(settings,log)
        fig=_figure(t[::max(1,len(t)//3000)],
                    [s[::max(1,len(t)//3000),i] for i in (0,3,4)],
                    ['S1','S4','S5'],'UCI322: Sinyal 100 Hz setelah interpolasi')
        files.append(figure_save(fig,out/'grid_uniform_100hz.png',
                     'Gambar: hasil interpolasi UCI 322 ke grid 100 Hz.'))
        metrics={'timestamp_audit':audit,'signal_shape':list(s.shape),
                 'resolution_s':0.01,'mode':settings.mode,
                 'note':'Full dataset statistics only in full mode.'}
        return _save_step(settings,step,metrics,files)
    if step=='1.2':
        t,c,s,_=_uniform(settings,log)
        start=int(np.searchsorted(t,1200));window=s[start:start+120000]
        if len(window)<4096:raise ValueError('Not enough post-warmup data for Welch PSD')
        fig,ax=plt.subplots(figsize=(9,4));metrics={'fs_hz':100,'channel_results':{}}
        for channel in (1,4,8):  # physical indices 1,4,8; exclude CO channel 2.
            sig=np.nan_to_num(window[:,channel-1].astype(float))
            freq,powr=welch_psd(sig,100,nperseg=16384)
            cutoff=freq_power_quantile(freq,powr,.99)
            inband=powr[freq>5];infre=freq[freq>5]
            interference=float(infre[np.argmax(inband)]) if len(inband) else None
            metrics['channel_results'][f'ch{channel}']={'power_99_below_hz':cutoff,
                   'above_5hz_peak_hz':interference}
            ax.semilogy(freq,np.maximum(powr,1e-14),label=f'Channel {channel}',alpha=.85)
        ax.axvline(.5,color='black',ls=':',label='Nyquist 1 Hz')
        ax.set(xlabel='Frekuensi (Hz)',ylabel='PSD (unit sensor²/Hz)',
               title='Welch PSD 100 Hz — UCI322',xlim=(0,50))
        ax.legend();ax.grid(alpha=.2)
        files.append(figure_save(fig,out/'psd_100hz.png',
                    'PSD Welch tiga kanal sebelum desimasi; garis putus-putus: Nyquist akhir 1 Hz.'))
        csv_save(out/'power_99_percent.csv',['channel','f99_hz','interference_peak_above5_hz'],
                 [[k,v['power_99_below_hz'],v['above_5hz_peak_hz']] for k,v in metrics['channel_results'].items()])
        files.append(out/'power_99_percent.csv')
        metrics['note']='Dampak desimasi tanpa anti-aliasing: interferensi >0.5 Hz terlipat ke bawah 0.5 Hz.'
        return _save_step(settings,step,metrics,files)
    if step=='1.3':
        t,c,s,_=_uniform(settings,log)
        log('FIR anti-aliasing tahap 100 → 10 Hz (semua 16 sensor) ...')
        # Preserve concentration setpoints as discrete controls: do NOT low-pass their step edges.
        x=s
        filt10,h1=decimate_fir(x,100,factor=10,cutoff=4.,numtaps=121)
        log('FIR anti-aliasing tahap 10 → 1 Hz ...')
        filt1,h2=decimate_fir(filt10,10,factor=10,cutoff=.4,numtaps=121)
        t1=t[::100][:len(filt1)]
        np.savez_compressed(settings.working/'uci322_1hz.npz',t=t1,
                   setpoint=c[::100][:len(t1)].astype('float32'),
                   sensor=filt1.astype('float32'))
        fig,axes=plt.subplots(1,2,figsize=(10,3.7))
        for ax,h,fs,newny,ttl in ((axes[0],h1,100,5,'100 → 10 Hz'),
                                  (axes[1],h2,10,.5,'10 → 1 Hz')):
            fr,resp=freq_response(h,fs)
            ax.plot(fr,resp);ax.axvline(newny,color='red',ls='--',label='Nyquist baru')
            ax.set(xlabel='Frekuensi (Hz)',ylabel='Magnitude (dB)',title=ttl,ylim=(-115,5))
            ax.legend();ax.grid(alpha=.2)
        files.append(figure_save(fig,out/'fir_anti_alias_frequency_response.png',
                     'Dua tahap FIR Hamming: cutoff 4 Hz dan 0.4 Hz, setiap tahap 121 tap.'))
        max_err=None
        try:
            from scipy.signal import decimate as scipy_decimate
            ref=scipy_decimate(scipy_decimate(np.asarray(x[:min(100000,len(x)),0],dtype=float),10,
                     ftype='fir',zero_phase=True),10,ftype='fir',zero_phase=True)
            # Compare the EXACT SAME input prefix, not the full-interval filtered result.
            same1,_=decimate_fir(x[:min(100000,len(x)),0],100,10,4.,121)
            same2,_=decimate_fir(same1,10,10,.4,121)
            cmp_len=min(len(ref),len(same2));
            max_err=float(np.max(np.abs(ref[:cmp_len]-same2[:cmp_len])))
        except Exception as e:log('Verifikasi SciPy tidak tersedia: '+str(e))
        metrics={'fs_initial_hz':100,'fs_after_stage1_hz':10,'fs_final_hz':1,
             'fir_stage1':{'taps':121,'cutoff_hz':4.},'fir_stage2':{'taps':121,'cutoff_hz':.4},
             'max_error_vs_scipy_decimate':max_err,'verification_note':
             'SciPy decimate uses a DIFFERENT prototype filter, hence max error is not expected to be zero.',
             'cache_rows':len(t1),'cache_path':'cache/uci322_1hz.npz','mode':settings.mode}
        return _save_step(settings,step,metrics,files)
    if step=='1.4':
        t,c,s=_load_1hz(settings,log)
        x=s[:,0].astype(float);fs=1.
        fd=np.gradient(x,1/fs)
        fig,ax=plt.subplots(figsize=(10,4))
        sl=slice(max(0,int(np.searchsorted(t,1200))),min(len(t),int(np.searchsorted(t,1900))))
        ax.plot(t[sl],fd[sl],label='Beda hingga',alpha=.6)
        metrics={'sampling_hz':fs,'channel':1,'results':{}}
        for w in (11,31):
            d=sg_derivative(x,fs,window=w,poly=3)
            ax.plot(t[sl],d[sl],label=f'SG window {w}',alpha=.8)
            metrics['results'][f'window_{w}']={'derivative_std':float(np.std(d[sl])),
                    'difference_std':float(np.std(fd[sl])),
                    'roughness_ratio':float(np.std(d[sl])/(np.std(fd[sl])+1e-12))}
        ax.set(xlabel='Waktu (s)',ylabel='Turunan sinyal / s',title='Turunan SG vs beda hingga')
        ax.legend();ax.grid(alpha=.25)
        files.append(figure_save(fig,out/'sg_derivative_comparison.png'))
        return _save_step(settings,step,metrics,files)
    if step=='1.5':
        t,c,s=_load_1hz(settings,log)
        n=min(len(t),len(s));t=t[:n];s=s[:n]
        results=[]
        for j in range(16):
            if settings.gas=='CO' and j==1:
                results.append({'channel':j+1,'excluded_faulty':True});continue
            y=np.log(np.maximum(s[:,j].astype(float),1e-3))
            trans=estimate_transients(t,c[:,0],y,max_events=(18 if settings.mode=='quick' else None))
            upward=[a['tau_s'] for a in trans if a['direction']=='up']
            downward=[a['tau_s'] for a in trans if a['direction']=='down']
            delays=[a['delay_s'] for a in trans]
            lag,cor=cross_lag(c[:,0],y,1.,max_lag_s=120)
            results.append({'channel':j+1,'n_events':len(trans),
                  'tau_up_median_s':float(np.median(upward)) if upward else None,
                  'tau_down_median_s':float(np.median(downward)) if downward else None,
                  'delay_median_s':float(np.median(delays)) if delays else None,
                  'cross_corr_lag_s':lag,'cross_corr_peak':cor})
        csv_save(out/'tau_delay_per_sensor.csv',
           ['channel','n_events','tau_up_median_s','tau_down_median_s','delay_median_s','cross_corr_lag_s'],
           [[d.get(k) for k in ['channel','n_events','tau_up_median_s','tau_down_median_s','delay_median_s','cross_corr_lag_s']] for d in results])
        files.append(out/'tau_delay_per_sensor.csv')
        sl=slice(max(0,int(np.searchsorted(t,1400))),min(len(t),int(np.searchsorted(t,2600))))
        fig,axes=plt.subplots(2,1,figsize=(10,5),sharex=True)
        axes[0].plot(t[sl],c[sl,0]);axes[0].set_ylabel(f'{settings.gas} setpoint (ppm)')
        axes[1].plot(t[sl],s[sl,0]);axes[1].set_ylabel('Channel 1 conductance')
        axes[1].set_xlabel('Time (s)');axes[0].set_title('UCI 322: setpoint vs delayed sensor response')
        files.append(figure_save(fig,out/'step_response_example.png'))
        metrics={'channels':results,'chamber_tau_theory_s':12,
            'method_note':'Discrete delayed 1st-order grid fit; report limitations and cross-correlation signs.',
            'mode':settings.mode}
        return _save_step(settings,step,metrics,files)
    if step=='1.6':
        chosen=select_308_experiments(settings,count=1)[0]
        exp=load_308(settings,exps=[chosen])[chosen]
        t=exp['time'];y=exp['signals'].astype(float)
        n=len(t);start=int(40*25);stop=int(170*25)
        spectra=[]
        for j in range(16):
            f,mag=fft_spectrum(y[start:stop,j],25,window='hann')
            spectra.append(mag)
        mean_mag=np.mean(spectra,axis=0)
        mask=(f>=.045)&(f<=.105)
        fb=float(f[mask][np.argmax(mean_mag[mask])])
        fig,axes=plt.subplots(1,2,figsize=(11,4))
        axes[0].plot(t,y[:,0],lw=.9,label='Sensor 1')
        axes[0].set(xlabel='Time (s)',ylabel='ΔR/R0',title=f'UCI308 {exp["lab"]}');axes[0].legend()
        axes[1].semilogy(f,np.maximum(mean_mag,1e-8),label='Mean spectrum, 16 sensors')
        for k in (1,2,3):axes[1].axvline(k*fb,ls='--',alpha=.6,label=f'{k}× fb' if k==1 else None)
        axes[1].set(xlim=(0,.6),xlabel='Frequency (Hz)',ylabel='Mean |DFT|',title=f'fb ≈ {fb:.4f} Hz');axes[1].legend()
        files.append(figure_save(fig,out/'uci308_spectrum.png'))
        log('UCI308: Butterworth orde 3 fasa nol (LP 0.01 Hz dan HP 0.07 Hz) ...')
        lp=zero_phase_butter(y,.01,25,'lowpass');hp=zero_phase_butter(y,.07,25,'highpass')
        fig,ax=plt.subplots(figsize=(10,3.7))
        ax.plot(t,y[:,0],label='raw',alpha=.5)
        ax.plot(t,lp[:,0],label='LP .01Hz');ax.plot(t,hp[:,0],label='HP .07Hz')
        ax.set(xlabel='Time (s)',ylabel='ΔR/R0',title='Butterworth order 3 forward–backward')
        ax.legend();files.append(figure_save(fig,out/'uci308_low_high_components.png'))
        # 13 consecutive breath cycles of ~12 seconds from t=40s; show approximate feature reconstruction.
        period=1/max(fb,.01);begin=40.;feats=[]
        ref=exp['feature_row']
        for sensor in range(16):
            for cycle in range(13):
                mask=(t>=begin+cycle*period)&(t<begin+(cycle+1)*period)
                if mask.sum()<2:continue
                alf=float(np.ptp(lp[mask,sensor]));ahf=float(np.ptp(hp[mask,sensor]))
                refa=ref.get(f'S{sensor+1}_r{cycle+1}_Alf',np.nan)
                refh=ref.get(f'S{sensor+1}_r{cycle+1}_Ahf',np.nan)
                feats.append([sensor+1,cycle+1,alf,ahf,refa,refh])
        csv_save(out/'uci308_13cycles_alf_ahf.csv',
                 ['sensor','cycle','Alf_reconstructed','Ahf_reconstructed','Alf_reference','Ahf_reference'],feats)
        files.append(out/'uci308_13cycles_alf_ahf.csv')
        metrics={'sample_exp':chosen,'sample_label':exp['lab'],'fs_hz':25,'breathing_frequency_hz':fb,
          'frequency_resolution_hz':25/(stop-start), 'harmonics_hz':[k*fb for k in (1,2,3)],
          'filter':{'order':3,'lp_hz':.01,'hp_hz':.07,'phase':'forward-backward'},
          'feature_rows':len(feats),'feature_note':'Comparison is exploratory; exact original cycle-alignment and amplitude definition may differ.'}
        return _save_step(settings,step,metrics,files)


def run_all(settings:Settings,log=print):
    for step in STEPS:
        log(f'Running Part1 {step} ...')
        run(settings,step,log)
    return settings.group('part1')
