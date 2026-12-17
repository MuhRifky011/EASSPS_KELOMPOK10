from __future__ import annotations
import gzip, io, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from .config import Settings


def archive_audit(settings:Settings):
    result={}
    for key in ('uci322','uci308','uci270'):
        with zipfile.ZipFile(settings.archive(key)) as z:
            result[key]={'files':[{'name':i.filename,'bytes':i.file_size} for i in z.infolist()],
                         'compressed_bytes':settings.archive(key).stat().st_size}
    return result


def load_322_raw(settings:Settings, *, until_s:float|None=None, from_s:float=0.0):
    """Reads real UCI322 ZIP directly; 19 whitespace-delimited numeric columns after header.
    Quick mode is a limited preview; full mode uses all data. No fabricated records.
    """
    name='ethylene_CO.txt' if settings.gas=='CO' else 'ethylene_methane.txt'
    parts=[]
    # Read in bounded chunks to avoid keeping a 1.3 GB *text* buffer in RAM.
    with zipfile.ZipFile(settings.archive('uci322')) as z, z.open(name) as inp:
        for chunk in pd.read_csv(inp,sep=r'\s+',skiprows=1,header=None,
                                 chunksize=100_000,dtype=np.float32,engine='c'):
            if chunk.shape[1]!=19:raise ValueError(f'UCI322 expected 19 numeric columns: {chunk.shape}')
            array=chunk.to_numpy(copy=False)
            selected=array[(array[:,0]>=from_s) & ((array[:,0]<=until_s) if until_s is not None else True)]
            if selected.size:parts.append(selected.copy())
            if until_s is not None and array[-1,0]>until_s:break
    if not parts:raise ValueError('No records in selected UCI322 time interval')
    arr=np.concatenate(parts,axis=0)
    return arr[:,0].astype(np.float64),arr[:,1:3].astype(np.float32),arr[:,3:].astype(np.float32)


def read_322_preview(settings:Settings):
    end=3400. if settings.mode=='quick' else None
    return load_322_raw(settings,until_s=end)


def load_308(settings:Settings,exps=None):
    """Get 16 sensor time series for requested experiment IDs, direct from ZIP + gzip.
    Rawdata 928 rows of 7500 signal values; returns {exp:{'signal','label',...}}.
    """
    exps = set(map(int,exps)) if exps is not None else None
    with zipfile.ZipFile(settings.archive('uci308')) as z:
        with z.open('features.csv') as f:
            feat=pd.read_csv(f)
        with z.open('rawdata.csv.gz') as f, gzip.GzipFile(fileobj=f) as g:
            raw=pd.read_csv(g,low_memory=False)
    snames=[x for x in raw.columns if x.startswith('dR_t')]
    if len(snames)!=7500:raise ValueError(f'UCI308 expected 7500 time columns; found {len(snames)}')
    result={}
    for exp,rows in raw.groupby('exp',sort=False):
        if exps is not None and int(exp) not in exps:continue
        rows=rows.sort_values('sensor')
        if len(rows)!=16:raise ValueError(f'Exp {exp}: expected 16 sensors, got {len(rows)}')
        sig=rows[snames].to_numpy(dtype=np.float32).T
        meta=feat[feat.exp==exp].iloc[0]
        result[int(exp)]={'signals':sig,'time':np.arange(len(sig),dtype=np.float64)/25.,
            'lab':str(meta['lab']),'gas':str(meta['gas']), 'feature_row':meta,
            'sensors':rows.sensor.to_numpy(dtype=int)}
    if not result:raise ValueError('No UCI308 experiments matched request')
    return result


def select_308_experiments(settings:Settings, count:int=3):
    with zipfile.ZipFile(settings.archive('uci308')) as z,z.open('features.csv') as f:
        df=pd.read_csv(f,usecols=['exp','gas','lab'])
    chosen=[]
    for gas in ('ethanol','acetone','mixture','air'):
        vals=df.loc[df.gas==gas,'exp'].tolist()
        if vals:chosen.append(int(vals[0]))
        if len(chosen)>=count:break
    return chosen


def load_270(settings:Settings):
    """Parser for UCI270 LIBSVM with 'class;concentration' first token."""
    xs=[]; cls=[]; conc=[]; batches=[]
    with zipfile.ZipFile(settings.archive('uci270')) as z:
        for b in range(1,11):
            with z.open(f'batch{b}.dat') as stream:
                for raw in stream:
                    row=raw.decode('ascii').strip().split()
                    if not row:continue
                    cl,ct=row[0].split(';')
                    v=np.zeros(128,dtype=np.float32)
                    for entry in row[1:]:
                        k,val=entry.split(':');idx=int(k)-1
                        if 0<=idx<128:v[idx]=float(val)
                    cls.append(int(cl));conc.append(float(ct));batches.append(b);xs.append(v)
    return {'X':np.stack(xs),'class':np.array(cls,dtype=int),'concentration':np.array(conc,dtype=np.float32),
            'batch':np.array(batches,dtype=int)}
