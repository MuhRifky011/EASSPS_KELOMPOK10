import numpy as np
import torch
from eas_app.dsp import (window_fir,freq_response,welch_psd,sg_derivative,
                         uniform_grid,zero_phase_butter,decimate_fir)
from eas_app.physics import chamber_response,MOXArray

def test_fir_rejects_outside_band():
    h=window_fir(100,4,121)
    f,db=freq_response(h,100)
    assert abs(db[0])<1e-5
    assert db[np.argmin(abs(f-15))]<-40

def test_welch_peak_for_sine():
    fs=100;t=np.arange(5000)/fs
    f,p=welch_psd(np.sin(2*np.pi*7*t),fs,2048)
    assert abs(f[np.argmax(p)]-7)<.1

def test_sg_derivative_linear():
    t=np.arange(101,dtype=float)
    got=sg_derivative(5+2*t,window=11,poly=3,fs=1)
    assert np.max(abs(got[7:-7]-2))<1e-8

def test_uniform_grid_reports_duplicate_and_gap():
    t=np.array([0,.01,.01,.03,.04])
    q,x,log=uniform_grid(t,np.arange(5),100)
    assert log['duplicate_timestamps']==1
    assert log['missing_intervals']==1
    assert len(q)==5

def test_mox_simulator_has_gradients():
    model=MOXArray(init_logG=np.ones(16)*7)
    conc=torch.ones((32,2))*2
    y=model.simulate(conc,torch.ones(16)*7)
    loss=y.mean();loss.backward()
    assert model.beta.grad is not None
    assert y.shape==(32,16)

def test_chamber_reacts_to_step():
    c=np.zeros((90,2),dtype=np.float32);c[10:,0]=100
    o=chamber_response(c,1,12)
    assert np.all(o[:10,0]==0)
    assert 0<o[20,0]<100

def test_butter_ordinal_finite():
    fs=25;x=np.sin(2*np.pi*.08*np.arange(2000)/fs)
    for typ in ('lowpass','highpass'):
        filt=zero_phase_butter(x,.07,fs,typ)
        assert len(filt)==len(x)
        assert np.isfinite(filt).all()
