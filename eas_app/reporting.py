"""Reproducible LaTeX report assets copied from actual numerical artifacts."""
from __future__ import annotations
import csv,shutil
from pathlib import Path

FIGURES=[
 ('fig01_psd_100hz','part1/1_2_welch_psd/psd_100hz.pdf',
  'Welch PSD sinyal 100 Hz dari tiga kanal sensor UCI 322.'),
 ('fig02_fir_anti_alias','part1/1_3_fir_decimation/fir_anti_alias_frequency_response.pdf',
  'Respons magnitudo dua tahap filter FIR anti-aliasing 100–10–1 Hz.'),
 ('fig03_step_response','part1/1_5_step_response/step_response_example.pdf',
  'Respons sensor terhadap perubahan setpoint gas dan efek tunda.'),
 ('fig04_uci308_spectrum','part1/1_6_uci308_spectrum/uci308_spectrum.pdf',
  'Spektrum modulasi aliran pada dataset UCI 308.'),
 ('fig05_model_vs_data','part2/part2_measured_vs_simulated.pdf',
  'Model P1: respons simulasi dan pengukuran pada data uji.'),
 ('fig06_rmse_heatmap','part3/part3_rmse_heatmap.pdf',
  'Hasil grid P2: heatmap RMSE pada fraksi label dan bobot fisika.'),
 ('fig07_concentration','part3/part3_true_vs_predicted.pdf',
  'Setpoint konsentrasi referensi dan estimasi PINN P2 pada potongan uji.'),
 ('fig08_latent_input','part4/part4_exp*_latent_and_fit.pdf',
  'P3: masukan laten bersama dan kecocokan respons 16 sensor.'),
 ('fig09_frequency_check','part4/part4_exp*_frequency_validation.pdf',
  'P3: validasi frekuensi menggunakan rasio DFT dan model teoritis.'),
]
TABLES=[
 ('tab01_tau_delay','part1/1_5_step_response/tau_delay_per_sensor.csv',
   ['channel','tau_up_median_s','tau_down_median_s','delay_median_s'],
   'Konstanta waktu naik/turun dan tunda dari respons tangga.'),
 ('tab02_r2','part2/sensor_parameters_and_r2.csv',
   ['channel','r2_train','r2_test','tau_up','tau_down'],
   'Kinerja identifikasi sistem dan estimasi konstanta waktu sensor.'),
 ('tab03_grid','part3/label_lambda_grid.csv',
   ['label_fraction','lambda','RMSE_gasX','RMSE_ethylene'],
   'Rangkuman RMSE konsentrasi pada grid eksperimen P2.'),
 ('tab04_tau_stability','part4/part4_tau_stability.csv',
   None,'Stabilitas konstanta waktu P3 antar-sampel UCI 308.'),
]

def latex_escape(text):
    value=str(text)
    for old,new in [('&',r'\&'),('%',r'\%'),('_',r'\_'),('#',r'\#'),('$',r'\$'),
                    ('{',r'\{'),('}',r'\}')]:value=value.replace(old,new)
    return value


def _sci(x):
    try:
        f=float(x)
        if abs(f)<10000:return f'{f:.3g}'
        return f'{f:.3e}'
    except Exception:return latex_escape(x)


def build_report_assets(settings):
    out=settings.output
    base=out/'report_assets';base.mkdir(exist_ok=True,parents=True)
    fdir=base/'figures';fdir.mkdir(exist_ok=True)
    tdir=base/'tables';tdir.mkdir(exist_ok=True)
    figtex=['% Automatically generated from code outputs; adjust layout if over 12 pages.']
    report_figures=[]
    for stem,source,caption in FIGURES:
        found=sorted(out.glob(source))
        if not found:continue
        src=found[0];target=fdir/(stem+'.pdf')
        shutil.copy2(src,target)
        psrc=src.with_suffix('.png')
        if psrc.exists():shutil.copy2(psrc,fdir/(stem+'.png'))
        figtex.extend([
           r'\begin{figure}[!t]',
           rf'\centering\includegraphics[width=\columnwidth]{{{stem}.pdf}}',
           rf'\caption{{{latex_escape(caption)}}}',
           rf'\label{{fig:{stem}}}',r'\end{figure}'])
        report_figures.append(stem)
    (base/'report_figures.tex').write_text('\n'.join(figtex)+'\n',encoding='utf-8')
    tabletex=['% Auto-created tables: inspect numerical precision and captions before submission.']
    report_tables=[]
    for stem,source,columns,caption in TABLES:
        p=out/source
        if not p.exists():continue
        with p.open(encoding='utf-8',newline='') as f:
            records=list(csv.DictReader(f))
        if not records:continue
        if columns is None:
            columns=[records[0].keys().__iter__().__next__(),
                     *[v for v in records[0] if v.startswith('exp')][:2],'cv']
        columns=[c for c in columns if c in records[0]]
        # A 16-sensor table can fit a 2-column IEEE paper with resized tabular.
        rows=[' & '.join(latex_escape(c) for c in columns)+r' \\ \midrule']
        for r in records[:max(16,len(records))]:
            rows.append(' & '.join(_sci(r.get(c,'')) for c in columns)+r' \\')
        content='\n'.join([r'\begin{table}[!t]',r'\centering\scriptsize',
             rf'\caption{{{latex_escape(caption)}}}',
             rf'\label{{tab:{stem}}}',r'\resizebox{\columnwidth}{!}{%',
             r'\begin{tabular}{'+'l'+'r'*(len(columns)-1)+'}',r'\toprule',
             '\n'.join(rows),r'\bottomrule\end{tabular}}',r'\end{table}'])
        tabletex.append(content);report_tables.append(stem)
        shutil.copy2(p,tdir/(stem+'.csv'))
    (base/'report_tables.tex').write_text('\n'.join(tabletex)+'\n',encoding='utf-8')
    template=settings.root/'report_template'/'main.tex'
    if template.exists():shutil.copy2(template,base/'main.tex')
    (base/'BACA_INI.txt').write_text(
      'Upload entire report_assets folder content (main.tex, report_figures.tex, report_tables.tex, figures/) to Overleaf. '
      'The LaTeX file is a template: fill text, verify all numerical results, comply with IEEE two-column 12-page limit. '
      'Do NOT present QUICK-mode outputs as final.\n',encoding='utf-8')
    return {'selected_figures':report_figures,'selected_tables':report_tables,
            'latex_main':str((base/'main.tex').relative_to(out))}
