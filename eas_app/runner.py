"""Unified command/dashboard execution API. No subprocess or localhost required."""
from __future__ import annotations
import json, shutil, datetime, uuid
from pathlib import Path
from .config import Settings
from .artifacts import aggregate, json_save,update_manifest


def assert_run_compatible(settings):
    f=settings.output/'run_manifest.json'
    if f.exists():
        data=json.loads(f.read_text('utf-8'))
        if (data.get('mode'),data.get('gas'))!=(settings.mode,settings.gas):
            raise RuntimeError('Existing RUN name has different mode or gas. Choose another Run name.')


def archive_for_rerun(settings,part,step,log=print):
    """Move superseded results outside the active run. Never present old dependent
    results as current after a prerequisite is explicitly recomputed."""
    out=settings.output
    targets=[]
    invalid=set()
    prefixes=[]
    def group(name):
        targets.append(out/name)
        invalid.add(name)
        prefixes.append(name+'/')
    def step1(number):
        from .part1 import SLUGS
        slug=SLUGS[number]
        targets.append(out/'part1'/slug)
        invalid.add('part1')
        prefixes.append('part1/'+slug)
    if part=='audit':
        targets.append(out/'dataset_audit.json')
        prefixes.append('audit/')
    elif part=='1':
        if step is None or step=='1.1':
            for number in ('1.1','1.2','1.3','1.4','1.5'):step1(number)
            if step is None:step1('1.6')
            targets.extend(settings.working/n for n in
                ('uci322_uniform_100hz.npz','uci322_audit.json','uci322_1hz.npz'))
            group('part2');group('part3')
        elif step=='1.3':
            for number in ('1.3','1.4','1.5'):step1(number)
            targets.append(settings.working/'uci322_1hz.npz')
            group('part2');group('part3')
        else:step1(step)
        targets.append(out/'part1'/'part1_metrics.json')
    elif part=='2':
        group('part2');group('part3')
    elif part=='3':
        group('part3')
    elif part=='4':
        group('part4')
        if step=='4.1' or step is None:
            targets.extend(settings.working/n for n in ('uci308_5hz.npz','uci308_5hz_meta.json'))
    elif part=='bonus':
        group('bonus')
    else:return
    names={'part1':'part1_metrics.json','part2':'part2_metrics.json',
           'part3':'part3_results.json','part4':'part4_results.json'}
    targets.extend(out/names[p] for p in sorted(invalid) if p in names)
    # Don't archive global report/export just for a first-time independent step.
    existing=[p for p in dict.fromkeys(targets) if p.exists()]
    if not existing:return
    stamp=datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'_'+uuid.uuid4().hex[:6]
    backup=settings.history_dir/settings.run_name/(stamp+'_'+part+('_'+step if step else ''))
    if part!='audit':
        for p in (out/'report_assets',out/'final_summary.json'):
            if p.exists():existing.append(p)
    backup.mkdir(parents=True,exist_ok=False)
    manifest=out/'run_manifest.json'
    if manifest.exists():shutil.copy2(manifest,backup/'run_manifest.json')
    for p in existing:
        dest=backup/p.relative_to(out)
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.move(str(p),str(dest))
    export=settings.export_dir/f'{settings.run_name}_RESULTS.zip'
    if part!='audit' and export.exists():shutil.move(str(export),str(backup/export.name))
    if manifest.exists():
        m=json.loads(manifest.read_text('utf-8'))
        m['records']={k:v for k,v in m.get('records',{}).items()
                      if not any(k.startswith(prefix) for prefix in prefixes)}
        json_save(manifest,m)
    log(f'RERUN: hasil lama dan hasil turunan yang perlu dihitung ulang disimpan di {backup}')
    if 'part2' in invalid or 'part3' in invalid:
        log('RERUN: jalankan kembali bagian yang bergantung pada data/model yang diperbarui.')


def execute(settings:Settings,part:str,step:str|None=None,log=print,force=False):
    assert_run_compatible(settings)
    if part=='3' and not (settings.output/'part2'/'mox_parameters.pt').exists():
        raise FileNotFoundError('Jalankan Bagian 2 dahulu: checkpoint model fisika belum tersedia.')
    if force and part not in ("all","export"):
        archive_for_rerun(settings,part,step,log)
    if part=='audit':
        from .datasets import archive_audit
        audit=archive_audit(settings)
        p=json_save(settings.output/'dataset_audit.json',audit)
        update_manifest(settings,'audit','datasets',[p]);return audit
    if part=='1':
        from .part1 import run,run_all
        result=run(settings,step,log) if step else run_all(settings,log)
    elif part=='2':
        from .part2 import run
        if not force and step and (settings.group('part2')/'part2_metrics.json').exists():
            result=json.loads((settings.group('part2')/'part2_metrics.json').read_text('utf-8'))
        else:result=run(settings,log)
    elif part=='3':
        from .part3 import run
        if not force and step and (settings.group('part3')/'part3_results.json').exists():
            result=json.loads((settings.group('part3')/'part3_results.json').read_text('utf-8'))
        else:result=run(settings,log)
    elif part=='4':
        from .part4 import run
        result=run(settings,step or '4.2',log,force=force)
    elif part=='bonus':
        from .bonus import run
        result=run(settings,log)
    elif part=='all':
        # Partial results remain available even if a later step fails.
        for p in ('1','2','3','4'):
            log(f'Running Part {p} ...')
            execute(settings,p,log=log,force=force)
        return aggregate(settings)[1]
    elif part=='export':
        file,summary=aggregate(settings);return {'file':str(file),'summary':summary}
    else:raise ValueError('Select audit / 1 / 2 / 3 / 4 / bonus / all / export')
    if part!='audit':
        from .steps import split_part2,split_part3,split_part4,split_bonus
        if part=='2':split_part2(settings)
        elif part=='3':split_part3(settings)
        elif part=='4':split_part4(settings)
        elif part=='bonus':split_bonus(settings)
        aggregate(settings)   # Always preserve partial aggregate and report assets.
    return result


def export_folder(settings:Settings,which='all'):
    """Export a selected folder; final export uses aggregated results."""
    from zipfile import ZipFile,ZIP_DEFLATED
    if which=='all':return aggregate(settings)[0]
    target=settings.output/which
    if not target.exists():raise FileNotFoundError(f'No results for {which}; run it first.')
    dest=settings.export_dir/f'{settings.run_name}_{which.replace("/","_")}.zip'
    dest.parent.mkdir(exist_ok=True,parents=True)
    with ZipFile(dest,'w',ZIP_DEFLATED,compresslevel=5) as z:
        for p in target.rglob('*'):
            if p.is_file():z.write(p,p.relative_to(settings.output.parent))
    return dest
