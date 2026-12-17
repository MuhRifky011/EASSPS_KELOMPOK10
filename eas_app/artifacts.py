from __future__ import annotations
import csv, json, math, shutil, zipfile, hashlib, datetime
from pathlib import Path
import numpy as np
from .config import Settings


def safe_json(o):
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.floating,)): return float(o) if np.isfinite(o) else None
    if isinstance(o, np.ndarray): return o.tolist()
    if isinstance(o, Path): return str(o)
    if isinstance(o, (float,)) and not math.isfinite(o): return None
    if isinstance(o, (np.bool_,)): return bool(o)
    raise TypeError(f'Unserializable {type(o)}')

def json_save(p: Path, obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False,default=safe_json),encoding='utf-8')
    tmp.replace(p)
    return p

def csv_save(p:Path, names, array):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(names)
        w.writerows(array)
    return p

def figure_save(fig, out:Path, caption:str|None=None):
    out.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out,dpi=190,bbox_inches='tight')
    fig.savefig(out.with_suffix('.pdf'),bbox_inches='tight')
    import matplotlib.pyplot as plt
    plt.close(fig)
    if caption:
        out.with_suffix('.caption.txt').write_text(caption,encoding='utf-8')
    return out

def update_manifest(settings:Settings, part:str,step:str, files:list[Path],metrics=None,notes=''):
    path=settings.output/'run_manifest.json'
    m=json.loads(path.read_text('utf-8')) if path.exists() else {
        'project':'EAS SPS PINN 2026/2027', 'mode':settings.mode,
        'gas':settings.gas,'seed':settings.seed,'records':{},
        'notice':'quick mode is a PREVIEW; full mode is required for assessment.'}
    m['records'][f'{part}/{step}']={
      'completed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
      'files':[str(p.relative_to(settings.output)) for p in files if p.exists() and p.is_relative_to(settings.output)],
      'notes':notes,'mode':settings.mode,'status':'completed'}
    json_save(path,m)
    return m

def aggregate(settings:Settings):
    """Unify per-step metrics, write four required file names, build report assets & ZIP."""
    out=settings.output
    for part, fname in [('part1','part1_metrics.json'),('part2','part2_metrics.json'),
                       ('part3','part3_results.json'),('part4','part4_results.json')]:
        folder=out/part
        if not folder.exists():continue
        target=folder/fname
        if part=='part1':
            items={}
            for p in sorted(folder.glob('1_*/metrics.json')):
                items[p.parent.name]=json.loads(p.read_text('utf-8'))
            if items:json_save(target,items)
        if target.exists():shutil.copy2(target,out/fname)
    assets=out/'report_assets'
    figd=assets/'figures'; tabd=assets/'tables'
    figd.mkdir(parents=True,exist_ok=True);tabd.mkdir(parents=True,exist_ok=True)
    figs=[];tables=[]
    for src in out.glob('part*/**/*'):
        if not src.is_file():continue
        if src.suffix.lower() in ('.pdf','.png') and src.parent.name!='report_assets':
            dest=figd/f'{src.parent.name}_{src.name}'
            shutil.copy2(src,dest);figs.append(str(dest.relative_to(out)))
        if src.suffix.lower()=='.csv':
            dest=tabd/f'{src.parent.name}_{src.name}'
            shutil.copy2(src,dest);tables.append(str(dest.relative_to(out)))
    manifest_path=out/'run_manifest.json'
    manifest=json.loads(manifest_path.read_text('utf-8')) if manifest_path.exists() else {}
    presence={f:(out/f).exists() for f in ('part1_metrics.json','part2_metrics.json','part3_results.json','part4_results.json')}
    from .reporting import build_report_assets
    report=build_report_assets(settings)
    summary={'mode':settings.mode,'gas':settings.gas,'json_outputs':presence,
             'figures':figs,'tables':tables,'report_assets':report,
             'completed_steps':list(manifest.get('records',{})),
             'ready_for_submission':settings.mode=='full' and all(presence.values()),
             'warning':'Presence does NOT imply the scientific requirements have all passed validation.'}
    json_save(out/'final_summary.json',summary)
    json_save(assets/'report_manifest.json',{'figures':figs,'tables':tables})
    export=settings.export_dir/f'{settings.run_name}_RESULTS.zip'
    export.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(export,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for src in out.rglob('*'):
            if src.is_file() and '/cache/' not in src.as_posix() and '/checkpoints/' not in src.as_posix():
                z.write(src,src.relative_to(out.parent))
    return export,summary
