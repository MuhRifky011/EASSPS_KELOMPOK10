"""Numerical SPS algorithms implemented without scipy.signal in the calculation path.
SciPy is used in explicit verification functions only, in accordance with the EAS PDF.
"""
from __future__ import annotations
import math
import numpy as np


def uniform_grid(t, values, fs=100.0):
    t=np.asarray(t,dtype=float); y=np.asarray(values,dtype=float)
    if y.ndim==1:y=y[:,None]
    if len(t)<2:raise ValueError('Not enough timestamps')
    # Preserve the LAST of repeated stamps (sensor may update at fixed clock ticks).
    idx=np.argsort(t,kind='stable')
    tt=t[idx]; yy=y[idx]
    uniq,starts,cnts=np.unique(tt,return_index=True,return_counts=True)
    keep=starts+cnts-1
    grid=np.arange(np.ceil(uniq[0]*fs),np.floor(uniq[-1]*fs)+0.5,1.0)/fs
    out=np.empty((len(grid),yy.shape[1]),dtype=np.float32)
    for c in range(yy.shape[1]):
        valid=np.isfinite(yy[keep,c]);
        if valid.sum()<2:out[:,c]=np.nan;continue
        out[:,c]=np.interp(grid,uniq[valid],yy[keep,c][valid]).astype(np.float32)
    dt=np.diff(t)
    audit={'original_rows':int(len(t)), 'uniform_rows':int(len(grid)),
        'duplicate_timestamps':int(np.count_nonzero(dt==0)),
        'missing_intervals':int(np.maximum(np.round(dt*fs).astype(np.int64)-1,0).sum()),
        'negative_intervals':int(np.count_nonzero(dt<0)),
        'median_raw_dt_s':float(np.median(dt)),
        'nominal_fs_hz':float(fs), 'time_begin_s':float(grid[0]),'time_end_s':float(grid[-1])}
    return grid,out,audit


def window_fir(fs,cutoff,numtaps=121,kind='lowpass',window='hamming'):
    if not (0<cutoff<fs/2):raise ValueError(f'Cutoff {cutoff} must be < Nyquist {fs/2}')
    if numtaps%2==0:raise ValueError('FIR needs odd numtaps')
    n=np.arange(numtaps,dtype=float)-(numtaps-1)/2
    h=2*cutoff/fs*np.sinc(2*cutoff/fs*n)
    w=np.hamming(numtaps) if window=='hamming' else np.hanning(numtaps)
    h*=w;h/=h.sum()
    if kind=='highpass':
        h=-h;h[numtaps//2]+=1
    return h


def fft_convolve_same(x,h):
    """Convolution via NumPy FFT, followed by center extraction."""
    x=np.asarray(x,dtype=float);h=np.asarray(h,dtype=float)
    n=len(x)+len(h)-1
    nfft=1 << ((n-1).bit_length())
    y=np.fft.irfft(np.fft.rfft(x,nfft)*np.fft.rfft(h,nfft),nfft)[:n]
    offset=(len(h)-1)//2
    return y[offset:offset+len(x)]


def apply_fir(signal,coefs):
    a=np.asarray(signal)
    if a.ndim==1:return fft_convolve_same(a,coefs)
    return np.stack([fft_convolve_same(a[:,i],coefs) for i in range(a.shape[1])],axis=-1)


def decimate_fir(y,fs,factor=10,cutoff=None,numtaps=121):
    if cutoff is None:cutoff=0.4*fs/factor
    h=window_fir(fs,cutoff,numtaps)
    # padding avoids treating beginning/end as artificial zero baselines
    pad=numtaps//2
    a=np.asarray(y)
    if a.ndim==1:
        ext=np.pad(a,(pad,pad),mode='reflect')
        return fft_convolve_same(ext,h)[pad:-pad:factor],h
    output=[]
    for j in range(a.shape[1]):
        ext=np.pad(a[:,j],(pad,pad),mode='reflect')
        output.append(fft_convolve_same(ext,h)[pad:-pad:factor])
    return np.stack(output,axis=1),h


def freq_response(h,fs,nfft=8192):
    f=np.fft.rfftfreq(nfft,1/fs)
    H=np.fft.rfft(h,nfft)
    return f,20*np.log10(np.maximum(np.abs(H),1e-12))


def welch_psd(x,fs,nperseg=4096,overlap=0.5):
    a=np.asarray(x,dtype=float)
    n=min(len(a),int(nperseg));step=max(1,int(n*(1-overlap)))
    if n<16:raise ValueError('PSD requires >=16 samples')
    w=np.hanning(n); power=np.zeros(n//2+1,dtype=float);k=0
    for start in range(0,len(a)-n+1,step):
        segment=a[start:start+n];segment=segment-np.mean(segment)
        ft=np.fft.rfft(segment*w)
        pp=(np.abs(ft)**2)/(fs*np.sum(w*w))
        if n%2==0:pp[1:-1]*=2
        else:pp[1:]*=2
        power+=pp;k+=1
    if k==0:raise RuntimeError('No Welch segments')
    freq=np.fft.rfftfreq(n,1/fs)
    return freq,power/k


def freq_power_quantile(f,p,q=.99):
    p=np.maximum(np.asarray(p),0)
    if p.sum()==0:return 0.0
    i=np.searchsorted(np.cumsum(p),p.sum()*q)
    return float(f[min(i,len(f)-1)])


def sg_weights(window=11,poly=3,deriv=1,dt=1.):
    if window%2!=1 or poly>=window:raise ValueError('Savitzky Golay needs odd window > poly degree')
    positions=np.arange(window)-window//2
    A=np.vander(positions,poly+1,increasing=True)
    # coefficients for local polynomial derivative at the center
    co=np.linalg.pinv(A)[deriv]*math.factorial(deriv)/(dt**deriv)
    return co


def sg_derivative(x,fs=1.,window=11,poly=3):
    coeff=sg_weights(window,poly,1,1/fs)
    a=np.asarray(x)
    pad=window//2
    if a.ndim==1:
        ext=np.pad(a,(pad,pad),mode='edge')
        return np.convolve(ext,coeff[::-1],mode='valid')
    return np.stack([sg_derivative(a[:,i],fs,window,poly) for i in range(a.shape[1])],axis=1)


def fft_spectrum(x,fs,window='hann'):
    a=np.asarray(x,dtype=float)
    a=a-np.mean(a)
    win=np.hanning(len(a)) if window=='hann' else np.ones(len(a))
    amp=np.abs(np.fft.rfft(a*win))*2/np.maximum(np.sum(win),1e-10)
    return np.fft.rfftfreq(len(a),1/fs),amp


def cross_lag(x,y,fs=1.,max_lag_s=120.):
    """Positive lag means y lags x. Simple explicit correlation using per-lag dot-products."""
    x=np.asarray(x,dtype=float);y=np.asarray(y,dtype=float)
    N=min(len(x),len(y));x=x[:N]-np.mean(x[:N]);y=y[:N]-np.mean(y[:N])
    x/=np.std(x)+1e-8;y/=np.std(y)+1e-8
    cap=min(int(max_lag_s*fs),N//3)
    shifts=np.arange(-cap,cap+1,dtype=int)
    correlations=[]
    for k in shifts:
        if k>=0:xx=x[:N-k or None];yy=y[k:]
        else:xx=x[-k:];yy=y[:N+k]
        correlations.append(float(np.dot(xx,yy)/max(len(xx),1)))
    idx=int(np.argmax(np.abs(correlations)))
    return float(shifts[idx]/fs),float(correlations[idx])


def butterworth_sos(order, cutoff, fs, kind='lowpass'):
    """Order-3 Butterworth digital design by analog poles & bilinear transform.
    Returns stable first-order and second-order digital sections; no scipy.signal design.
    """
    if order!=3:raise ValueError('EAS calls for Butterworth order=3')
    if not 0<cutoff<fs/2:raise ValueError('Invalid cutoff')
    omega=2*fs*np.tan(np.pi*cutoff/fs)
    poles=np.array([np.exp(1j*np.pi*(2*k+order+1)/(2*order)) for k in range(order)])
    if kind=='lowpass':analog=poles*omega; zero=-1.0; ref=1.
    elif kind=='highpass':analog=omega/poles; zero=1.0; ref=-1.
    else:raise ValueError('lowpass or highpass')
    digital=(2*fs+analog)/(2*fs-analog)
    realpole=digital[np.argmin(np.abs(digital.imag))].real
    complexpole=digital[np.argmax(digital.imag)]
    sections=[]
    for ps in ([realpole],[complexpole,complexpole.conjugate()]):
        bs=np.poly([zero]*len(ps)).real;az=np.poly(ps).real
        gain=np.polyval(az,ref)/np.polyval(bs,ref)
        bs*=gain
        sections.append((bs,az))
    return sections


def _filter_section(x,b,a):
    """Direct-form-II transposed with per-section coefficients for stability."""
    b=np.pad(np.asarray(b,dtype=float),(0,3-len(b)))
    a=np.pad(np.asarray(a,dtype=float),(0,3-len(a)))
    out=np.empty(len(x),dtype=float);s1=s2=0.
    for i,v in enumerate(x):
        y=b[0]*v+s1
        s1=b[1]*v-a[1]*y+s2
        s2=b[2]*v-a[2]*y
        out[i]=y
    return out


def _cascade(x,sections):
    y=np.asarray(x,dtype=float)
    for b,a in sections:y=_filter_section(y,b,a)
    return y


def zero_phase_butter(x,cutoff,fs,kind='lowpass'):
    sections=butterworth_sos(3,cutoff,fs,kind)
    a=np.asarray(x)
    if a.ndim==2:return np.stack([zero_phase_butter(a[:,i],cutoff,fs,kind) for i in range(a.shape[1])],axis=1)
    # reflection helps decrease (but does not eliminate) edge transients
    pad=min(max(36,int(4*fs/max(cutoff,0.01))),len(a)//3)
    v=np.pad(a,(pad,pad),mode='reflect') if pad else a
    y=_cascade(v,sections)
    y=_cascade(y[::-1],sections)[::-1]
    return y[pad:-pad] if pad else y


def estimate_transients(t,sp,y,max_events=24):
    """Fit simple delayed 1st-order curves on isolated setpoint steps.
    Returns data-grounded delay and tau estimates; not a full chamber/sensor joint fit.
    """
    t=np.asarray(t);sp=np.asarray(sp);y=np.asarray(y)
    diff=np.abs(np.diff(sp));idx=np.flatnonzero(diff>1e-6)+1
    idx=idx[(idx>0)&(idx<len(sp)-80)]
    isolated=[]
    for i,n in enumerate(idx):
        before=(n-idx[i-1]) if i else np.inf
        after=(idx[i+1]-n) if i+1<len(idx) else np.inf
        if before>=75 and after>=75:isolated.append(n)
    if max_events:isolated=isolated[:max_events]
    out=[]
    for n in isolated:
        dur=min(75,len(y)-n)
        ys=y[n:n+dur];tt=np.arange(dur,dtype=float)
        if not np.all(np.isfinite(ys)):continue
        before=np.median(y[max(0,n-20):n]); target=np.median(ys[-12:]);amp=target-before
        if abs(amp)<1e-7:continue
        best=(float('inf'),None,None)
        for delay in (0,3,6,10,15,20,25):
            for tau in (3,6,10,15,20,30,45,60,90):
                shape=1-np.exp(-np.maximum(tt-delay,0)/tau)
                # Fit amplitude by least squares, baseline anchored at pre-step.
                scale=np.dot(ys-before,shape)/(np.dot(shape,shape)+1e-12)
                err=np.mean((ys-before-scale*shape)**2)
                if err<best[0]:best=(err,delay,tau)
        out.append({'time_s':float(t[n]),'direction':'up' if amp>0 else 'down',
                    'tau_s':float(best[2]),'delay_s':float(best[1]),'mse':float(best[0])})
    return out
