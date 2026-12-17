"""Reproducible one-command-per-part entrypoint required by the EAS PDF."""
from __future__ import annotations
import argparse,json,traceback,sys
from pathlib import Path
from .config import Settings
from .runner import execute
from .artifacts import safe_json


def main(argv=None):
    parser=argparse.ArgumentParser(description='EAS SPS PINN 2026/2027: reproducible runner')
    parser.add_argument('--part',required=True,choices=['audit','1','2','3','4','bonus','all','export'])
    parser.add_argument('--step',help='Specific PDF subtask e.g. 1.3, 4.1')
    parser.add_argument('--mode',default='quick',choices=['quick','full'])
    parser.add_argument('--gas',default='CO',choices=['CO','methane'])
    parser.add_argument('--run',default=None,help='Experiment folder (unique for mode/gas)')
    parser.add_argument('--root',default=None,help='Project root containing data_archives')
    parser.add_argument('--force',action='store_true',help='Recompute, archive previous/dependent outputs in history')
    a=parser.parse_args(argv)
    run_name=a.run or f'RUN_{a.mode.upper()}_{a.gas.upper()}'
    settings=Settings(mode=a.mode,gas=a.gas,run_name=run_name,
                      **({'root':Path(a.root)} if a.root else {}))
    try:
        print(f'[EAS SPS] {a.part=} {a.step=} {settings.mode=} {settings.gas=} {settings.output=}',flush=True)
        result=execute(settings,a.part,a.step,log=lambda x:print(x,flush=True),force=a.force)
        if isinstance(result,dict):print('RESULT:',json.dumps(result,default=safe_json)[:1600])
        print('SUCCESS. See:',settings.output)
        return 0
    except Exception:
        traceback.print_exc();return 1

if __name__=='__main__':sys.exit(main())
