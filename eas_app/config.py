from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import os, sys

ROOT = (Path(sys.executable).resolve().parent if getattr(sys, "frozen", False)
        else Path(__file__).resolve().parents[1])
ARCHIVES = {
    'uci322': 'gas+sensor+array+under+dynamic+gas+mixtures.zip',
    'uci308': 'gas+sensor+array+under+flow+modulation.zip',
    'uci270': 'gas+sensor+array+drift+dataset+at+different+concentrations.zip',
}

@dataclass
class Settings:
    mode: str = 'quick'  # quick = exploratory subset; full = full EAS experiment
    gas: str = 'CO'      # CO or methane
    run_name: str = 'RUN_001'
    root: Path = ROOT
    seed: int = 2026
    output_root: Path | None = None

    def __post_init__(self):
        self.root = Path(self.root).resolve()
        if self.output_root is not None:
            self.output_root = Path(self.output_root).expanduser().resolve()
        if self.mode not in ('quick', 'full'):
            raise ValueError('Mode must be quick or full')
        if self.gas not in ('CO', 'methane'):
            raise ValueError('Gas must be CO or methane')
        if not self.run_name or not all(c.isalnum() or c in '_-' for c in self.run_name):
            raise ValueError('Run name must only contain letters, digits, underscore or dash')
    @property
    def storage_root(self) -> Path:
        return self.output_root if self.output_root is not None else self.root

    @property
    def run_path(self) -> Path:
        return self.storage_root / 'runs' / self.run_name

    @property
    def output(self) -> Path:
        path = self.run_path
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def export_dir(self) -> Path:
        return self.storage_root / 'exports'

    @property
    def history_dir(self) -> Path:
        return self.storage_root / 'history'
    @property
    def archives(self) -> Path:
        return Path(os.environ.get('EAS_DATA',self.root/'data_archives'))
    @property
    def working(self) -> Path:
        p=self.output/'cache';p.mkdir(parents=True,exist_ok=True);return p
    def archive(self, key: str) -> Path:
        v=self.archives/ARCHIVES[key]
        if not v.exists():
            raise FileNotFoundError(f'Dataset not found: {v}\nKeep original ZIP in data_archives/ or set EAS_DATA.')
        return v
    def group(self, part: str, step: str|None=None) -> Path:
        p=self.output/part
        if step:p=p/step
        p.mkdir(parents=True,exist_ok=True)
        return p
