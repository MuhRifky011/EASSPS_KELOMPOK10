"""Gas chamber / MOX physics and torch differentiable ODE solver, PDF Eq.(2)-(5)."""
from __future__ import annotations
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F


def chamber_response(c_in,ts=1.,tau_c=12.,delay_s=0.,enabled=True):
    """First-order chamber ZOH: c[n]=a*c[n-1]+(1-a)*c_in[n-delay]."""
    c=np.asarray(c_in,dtype=np.float32)
    if not enabled:return c.copy()
    out=np.empty_like(c);out[0]=c[0]
    delay=int(round(delay_s/ts))
    a=np.exp(-ts/tau_c)
    for n in range(1,len(c)):
        p=max(0,n-delay)
        out[n]=a*out[n-1]+(1-a)*c[p]
    return out


class MOXArray(nn.Module):
    def __init__(self,n_sensors=16,init_logG=None, symmetric=False,tau_min=1.):
        super().__init__()
        if init_logG is None:init_logG=np.ones(n_sensors)*7.
        self.g0=nn.Parameter(torch.tensor(init_logG,dtype=torch.float32).clone())
        self.log_kX=nn.Parameter(torch.full((n_sensors,),-3.))
        self.log_kE=nn.Parameter(torch.full((n_sensors,),-3.))
        self.beta=nn.Parameter(torch.full((n_sensors,),.1))
        self.log_tau_up=nn.Parameter(torch.full((n_sensors,),3.))
        self.log_tau_down=self.log_tau_up if symmetric else nn.Parameter(torch.full((n_sensors,),3.2))
        self.tau_min=float(tau_min)
        self.symmetric=symmetric

    def taus(self):
        return self.tau_min+F.softplus(self.log_tau_up).exp().clamp(max=500),\
               self.tau_min+F.softplus(self.log_tau_down).exp().clamp(max=500)

    def equilibrium(self,c):
        xx=c[...,0,None];ee=c[...,1,None]
        argument=1+F.softplus(self.log_kX)*xx+F.softplus(self.log_kE)*ee
        return self.g0+self.beta*torch.log(torch.clamp(argument,min=1e-8))

    def simulate(self,c,initial,ts=1.):
        """Differentiable Euler solution, t=0 initialized with measured sensor state."""
        up,dn=self.taus();y=initial
        results=[y]
        eq=self.equilibrium(c)
        for i in range(1,len(c)):
            diff=eq[i-1]-y
            tau=torch.where(diff>=0,up,dn)
            # stable exact exponential relaxation for 1-sample ZOH, Euler-equivalent at small ts.
            y=y+(-torch.expm1(-ts/tau))*diff
            results.append(y)
        return torch.stack(results)

    def residual(self,measured,derivative,pred_conc):
        up,dn=self.taus()
        target=self.equilibrium(pred_conc)
        tau=torch.where(target-measured>=0,up,dn)
        return derivative-(target-measured)/tau

    def export(self):
        with torch.no_grad():
            up,dn=self.taus()
            return {'g0':self.g0.detach().tolist(),
                    'kX':F.softplus(self.log_kX).detach().tolist(),
                    'kE':F.softplus(self.log_kE).detach().tolist(),
                    'beta':self.beta.detach().tolist(),
                    'tau_up':up.detach().tolist(),'tau_down':dn.detach().tolist(),
                    'tau_min_s':self.tau_min,'symmetric':self.symmetric}


def load_mox(checkpoint):
    d=torch.load(checkpoint,map_location='cpu',weights_only=False)
    model=MOXArray(n_sensors=len(d['init_logG']),init_logG=d['init_logG'],
                   symmetric=d['symmetric'],tau_min=d['tau_min'])
    model.load_state_dict(d['state_dict']);model.eval()
    return model,d
