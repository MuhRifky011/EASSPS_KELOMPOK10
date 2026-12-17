"""Native Qt dashboard. No Streamlit, browser, webview, or localhost server."""
from __future__ import annotations
import os
import subprocess
import sys
import traceback
from pathlib import Path
from tempfile import TemporaryFile

from PySide6.QtCore import QObject, QPoint, QRect, QSettings, QSignalBlocker, QThread, Qt, Signal, Slot
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QFormLayout, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMainWindow, QMessageBox, QPlainTextEdit,
    QPushButton, QScrollArea, QSizePolicy, QTabWidget, QTreeWidget, QTreeWidgetItem,
    QVBoxLayout, QWidget,
)

from .config import Settings,ROOT
from .runner import execute,export_folder
from .studio_theme import WORKSPACE_STYLE

MENU = [
 ('Pengelola data','audit',None,'Periksa ketersediaan dan ukuran tiga arsip dataset UCI'),
 ('1.1 Grid seragam 100 Hz','1','1.1','Interpolasi UCI 322 dan audit stempel waktu yang duplikat atau terlewat'),
 ('1.2 Welch PSD','1','1.2','Hitung PSD untuk minimal tiga kanal dan cari frekuensi yang mencakup 99% daya'),
 ('1.3 FIR dan desimasi','1','1.3','FIR Hamming anti-aliasing 100 → 10 → 1 Hz, dengan verifikasi SciPy dan cache'),
 ('1.4 Turunan Savitzky-Golay','1','1.4','Bandingkan dua jendela Savitzky-Golay dengan beda hingga'),
 ('1.5 Respons tangga','1','1.5','Deteksi perubahan tangga, lalu estimasi τ naik dan turun, delay, serta korelasi silang'),
 ('1.6 Spektrum UCI 308','1','1.6','DFT, Butterworth low-pass dan high-pass orde 3, serta 13 siklus Alf/Ahf'),
 ('2.1 Model chamber dan MOX','2','2.1','Chamber 12 s dan MOX orde 1, diproses bersama 2.2–2.5'),
 ('2.2 Multiple shooting','2','2.2','Identifikasi parameter g₀, kX, kE, β, τ+ dan τ− bersama 2.1–2.5'),
 ('2.3 Evaluasi R²','2','2.3','Simulasi bebas 1000 s dan pengukuran R² untuk data latih dan uji, diproses bersama 2.1–2.5'),
 ('2.4 Ablasi','2','2.4','Bandingkan model simetris, asimetris, dengan dan tanpa chamber, serta dua W'),
 ('2.5 Pengukuran dan simulasi','2','2.5','Bandingkan keluaran model dengan sensor pada data uji, diproses bersama 2.1–2.5'),
 ('3.1 Model residual','3','3.1','InverseNet dan residual fisika, diproses bersama 3.2–3.6'),
 ('3.2 Label × λ × seed','3','3.2','Quick menjalankan 6 eksperimen, Full menjalankan kisi 3 × 5 × 3 atau 45 eksperimen'),
 ('3.3 Model pembanding','3','3.3','Bandingkan model physics-only dan data-only bersama 3.1–3.6'),
 ('3.4 RMSE, R², dan lag','3','3.4','Evaluasi dengan data uji terpisah dari data latih, diproses bersama 3.1–3.6'),
 ('3.5 Heatmap dan prediksi','3','3.5','Heatmap RMSE dan prediksi 1200 s, diproses bersama 3.1–3.6'),
 ('3.6 Diskusi fisika','3','3.6','Tinjau pengaruh regularisasi fisika bersama hasil 3.1–3.6'),
 ('4.1 Data 25 → 5 Hz','4','4.1','FIR anti-aliasing dan normalisasi UCI 308'),
 ('4.2 PINN autograd','4','4.2','Latih FourierNet untuk 16 sensor dan u(t). Hasilnya dipakai pada 4.2–4.6.'),
 ('4.3 Ambiguitas dan τmin','4','4.3','K₁ = 1, u ≥ 0, dan τ ≥ τmin dari hasil pelatihan 4.2'),
 ('4.4 Kurva sensor dan u(t)','4','4.4','Bandingkan sinyal sensor dan kurva laten u(t) dari hasil pelatihan 4.2'),
 ('4.5 Validasi frekuensi','4','4.5','Bandingkan rasio DFT terukur dengan teori low-pass memakai hasil pelatihan 4.2'),
 ('4.6 Tiga kelas','4','4.6','Ulangi eksperimen pada tiga sampel dari kelas berbeda dalam mode Full'),
 ('Bonus B1–B3 · Drift','bonus',None,'EMA, drift, regresi, dan perbandingan per batch pada UCI 270'),
 ('Hasil dan ekspor','export',None,'Validasi berkas JSON, grafik, tabel, dan ZIP ekspor'),
]

SECTIONS = {
    '1': ('Bagian 1 · DSP', '20%'),
    '2': ('Bagian 2 · Model sensor', '25%'),
    '3': ('Bagian 3 · Estimasi gas', '30%'),
    '4': ('Bagian 4 · PINN', '25%'),
}


def label(text='', role='', *, wrap=False):
    widget = QLabel(text)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setObjectName(role)
    widget.setWordWrap(wrap)
    return widget


def action(text, callback, *, role=''):
    button = QPushButton(text)
    button.setObjectName(role)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.clicked.connect(callback)
    return button


def divider():
    line = QFrame()
    line.setObjectName('divider')
    line.setFixedHeight(1)
    return line


class ChoiceBox(QComboBox):
    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor('#425750' if self.isEnabled() else '#748982'), 1.5)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        x = self.width() - 16
        y = self.height() // 2
        painter.drawLine(QPoint(x - 4, y - 2), QPoint(x, y + 2))
        painter.drawLine(QPoint(x, y + 2), QPoint(x + 4, y - 2))


class FigurePreview(QLabel):
    def __init__(self):
        super().__init__()
        self._figure_image = QPixmap()
        self.setObjectName('figurePreview')
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setWordWrap(True)
        self.setMinimumSize(0, 0)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)

    def show_message(self, message):
        self._figure_image = QPixmap()
        self.setText(message)
        self.setAccessibleName('Pratinjau grafik')
        self.setAccessibleDescription(message)
        self.update()

    def show_image(self, pixmap, filename):
        self._figure_image = pixmap
        self.clear()
        self.setAccessibleName('Pratinjau grafik')
        self.setAccessibleDescription(filename)
        self.update()

    def image_rect(self):
        bounds = self.rect().adjusted(12, 12, -12, -12)
        if self._figure_image.isNull() or bounds.isEmpty():
            return QRect()
        target_size = self._figure_image.size().scaled(
            bounds.size(), Qt.AspectRatioMode.KeepAspectRatio
        )
        target = bounds
        target.setSize(target_size)
        target.moveCenter(self.rect().center())
        return target

    def paintEvent(self, event):
        super().paintEvent(event)
        if self._figure_image.isNull():
            return
        target = self.image_rect()
        if target.isEmpty():
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawPixmap(target, self._figure_image)


class Worker(QObject):
    finished=Signal(object);failed=Signal(str);logged=Signal(str)
    def __init__(self,settings,part,step):
        super().__init__();self.settings=settings;self.part=part;self.step=step
    @Slot()
    def execute(self):
        try:
            result=execute(self.settings,self.part,self.step,log=lambda s:self.logged.emit(str(s)),force=True)
            self.finished.emit(result)
        except Exception:
            self.failed.emit(traceback.format_exc())

class Studio(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('EAS SPS | PINN Laboratory')
        self.setMinimumSize(960, 620)
        self.resize(1380, 840)

        asset_base = Path(getattr(sys, '_MEIPASS', str(ROOT)))
        icon = asset_base / 'assets' / 'enose_icon.ico'
        if icon.exists():
            self.setWindowIcon(QIcon(str(icon)))

        self._job = None
        self._worker = None
        self._outcome = None
        self.selected = ('audit', None)
        self._compact = None
        self._preferences = QSettings('EAS SPS', 'PINN Laboratory')
        self._output_root = self._preferences.value('outputFolder', '', type=str)
        self._build_ui()
        self.setStyleSheet(WORKSPACE_STYLE)
        self._update_density()
        self._choose(self.tree.currentItem(), None)

    def _build_ui(self):
        workspace = QWidget()
        workspace.setObjectName('workspace')
        self.setCentralWidget(workspace)
        root = QHBoxLayout(workspace)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.sidebar = self._build_sidebar()
        root.addWidget(self.sidebar)

        body = QWidget()
        root.addWidget(body, 1)
        content = QVBoxLayout(body)
        self.content_layout = content
        content.setSpacing(16)

        page_header = QVBoxLayout()
        page_header.setSpacing(4)
        self.context_label = label(role='contextLabel')
        self.title = label(role='pageTitle', wrap=True)
        self.description = label(role='subtle', wrap=True)
        page_header.addWidget(self.context_label)
        page_header.addWidget(self.title)
        page_header.addWidget(self.description)
        content.addLayout(page_header)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        self.status = label('Belum dijalankan', 'statusLabel', wrap=True)
        toolbar.addWidget(self.status, 0, Qt.AlignmentFlag.AlignVCenter)
        toolbar.addStretch()
        self.export_step = action('Ekspor ZIP', self._export_selected)
        self.run_step = action('Jalankan langkah', self._run_selected, role='primaryAction')
        toolbar.addWidget(self.export_step)
        toolbar.addWidget(self.run_step)
        content.addLayout(toolbar)

        self.tabs = QTabWidget()
        self.tabs.tabBar().setExpanding(False)
        self.tabs.setAccessibleName('Tampilan hasil eksperimen')
        self.tabs.addTab(self._build_summary_tab(), 'Ringkasan')
        self.tabs.addTab(self._build_figure_tab(), 'Grafik')
        self.tabs.addTab(self._build_files_tab(), 'JSON dan CSV')
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setAccessibleName('Log pemrosesan')
        self.log.setPlaceholderText('Log muncul saat eksperimen dijalankan')
        log_page, log_layout = self._tab_page()
        log_layout.addWidget(self.log)
        self.tabs.addTab(log_page, 'Log proses')
        content.addWidget(self.tabs, 1)

        self.mode.currentTextChanged.connect(self._setting_changed)
        self.gas.currentTextChanged.connect(self._setting_changed)
        self.runid.editingFinished.connect(self._refresh_current)
        self.tree.currentItemChanged.connect(self._choose)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, 'figure_rail'):
            self._update_density()

    def _update_density(self):
        compact = self.width() < 1120
        if compact == self._compact:
            return
        self._compact = compact
        self.sidebar.setFixedWidth(248 if compact else 284)
        margin = 20 if compact else 28
        self.content_layout.setContentsMargins(margin, 24, margin, 24)
        self.figure_rail.setMinimumWidth(128 if compact else 148)
        self.figure_rail.setMaximumWidth(164 if compact else 228)

    def _build_sidebar(self):
        sidebar = QFrame()
        sidebar.setObjectName('sidebar')
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(20, 24, 20, 20)
        layout.setSpacing(8)

        brand = QVBoxLayout()
        brand.setSpacing(4)
        brand.addWidget(label('EAS SPS / PINN', 'brand'))
        brand.addWidget(label('Laboratorium sinyal · 2026/2027', 'hint'))
        layout.addLayout(brand)
        layout.addSpacing(8)
        layout.addWidget(divider())
        layout.addSpacing(4)
        layout.addWidget(label('Eksperimen', 'sectionLabel'))

        form = QFormLayout()
        form.setHorizontalSpacing(8)
        form.setVerticalSpacing(8)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.runid = QLineEdit('RUN_QUICK_CO')
        self.runid.setToolTip('Gunakan huruf, angka, garis bawah, atau tanda hubung')
        self.mode = ChoiceBox()
        self.mode.addItem('Quick', 'quick')
        self.mode.addItem('Full', 'full')
        self.gas = ChoiceBox()
        self.gas.addItem('CO', 'CO')
        self.gas.addItem('Metana', 'methane')
        for field_title, field in (
            ('Run ID', self.runid), ('Mode', self.mode), ('Gas UCI 322', self.gas)
        ):
            field_label = label(field_title, 'fieldLabel')
            field_label.setBuddy(field)
            field.setAccessibleName(field_title)
            if isinstance(field, QComboBox):
                field.setCursor(Qt.CursorShape.PointingHandCursor)
            form.addRow(field_label, field)
        layout.addLayout(form)
        self.mode_note = label(role='hint', wrap=True)
        layout.addWidget(self.mode_note)
        self._update_mode_note()

        layout.addSpacing(4)
        layout.addWidget(divider())
        layout.addSpacing(4)
        layout.addWidget(label('Alur kerja', 'sectionLabel'))
        self.tree = QTreeWidget()
        self.tree.setObjectName('workflow')
        self.tree.setAccessibleName('Alur kerja menurut nomor bagian EAS')
        self.tree.setHeaderHidden(True)
        self.tree.setUniformRowHeights(True)
        self.tree.setIndentation(16)
        self.tree.setMinimumHeight(112)
        self.tree.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.tree.setTextElideMode(Qt.TextElideMode.ElideRight)
        layout.addWidget(self.tree, 1)

        groups = {}
        for name, part, step, description in MENU:
            tree_item = QTreeWidgetItem([name])
            tree_item.setData(0, Qt.ItemDataRole.UserRole, (part, step, description, name))
            tree_item.setToolTip(0, name)
            if part in SECTIONS:
                if part not in groups:
                    heading, weight = SECTIONS[part]
                    group_label = f'{heading} ({weight})'
                    group = QTreeWidgetItem(self.tree, [group_label])
                    group.setFlags(group.flags() & ~Qt.ItemFlag.ItemIsSelectable)
                    group.setToolTip(0, group_label)
                    group_font = QFont()
                    group_font.setWeight(QFont.Weight.DemiBold)
                    group.setFont(0, group_font)
                    groups[part] = group
                groups[part].addChild(tree_item)
            else:
                self.tree.addTopLevelItem(tree_item)

        self.tree.setCurrentItem(self.tree.topLevelItem(0))

        layout.addWidget(divider())
        self.run_part = action('Jalankan bagian ini', self._run_part)
        self.run_all = action('Jalankan semua bagian utama', lambda: self._start('all', None))
        self.open_dir = action('Buka folder hasil', self._open_output, role='utilityAction')
        layout.addWidget(self.run_part)
        layout.addWidget(self.run_all)
        layout.addWidget(self.open_dir)
        return sidebar

    def _tab_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)
        return page, layout

    def _build_summary_tab(self):
        page, tab = self._tab_page()
        scroll = QScrollArea()
        scroll.setObjectName('summaryScroll')
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setAccessibleName('Ringkasan hasil')
        tab.addWidget(scroll)
        summary = QWidget()
        summary.setObjectName('summaryBody')
        scroll.setWidget(summary)
        layout = QVBoxLayout(summary)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(16)

        header = QVBoxLayout()
        header.setSpacing(4)
        self.summary_title = label('Keluaran eksperimen', 'summaryTitle', wrap=True)
        self.summary_detail = label(role='subtle', wrap=True)
        header.addWidget(self.summary_title)
        header.addWidget(self.summary_detail)
        layout.addLayout(header)
        layout.addWidget(divider())

        counts = QHBoxLayout()
        counts.setSpacing(32)
        self.figure_count = self._add_count(counts, 'Grafik PNG')
        self.file_count = self._add_count(counts, 'Berkas JSON dan CSV')
        counts.addStretch()
        layout.addLayout(counts)

        folder = QFrame()
        folder.setObjectName('outputFolder')
        folder_layout = QHBoxLayout(folder)
        folder_layout.setContentsMargins(16, 12, 16, 12)
        folder_layout.setSpacing(8)
        folder_layout.addWidget(label('Lokasi hasil', 'sectionLabel'))
        folder_layout.addStretch()
        self.choose_output = action('Pilih folder…', self._choose_output_folder)
        self.choose_output.setAccessibleName('Pilih folder penyimpanan hasil')
        self.choose_output.setToolTip('Folder induk untuk runs, exports, dan history')
        folder_layout.addWidget(self.choose_output)
        layout.addWidget(folder)

        layout.addWidget(label(
            'Grafik PNG dan PDF serta tabel CSV tersimpan otomatis saat langkah selesai',
            'hint', wrap=True,
        ))
        layout.addStretch()
        return page

    @staticmethod
    def _add_count(layout, name):
        stat = QVBoxLayout()
        stat.setSpacing(4)
        title = label(name, 'countLabel')
        value = label('0', 'countValue')
        value.setAccessibleName(name)
        stat.addWidget(value)
        stat.addWidget(title)
        layout.addLayout(stat)
        return value

    def _build_figure_tab(self):
        page = QWidget()
        layout = QHBoxLayout(page)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        rail = QFrame()
        self.figure_rail = rail
        rail.setObjectName('artifactRail')
        rail_layout = QVBoxLayout(rail)
        rail_layout.setContentsMargins(12, 12, 12, 12)
        rail_layout.setSpacing(8)
        rail_layout.addWidget(label('Berkas grafik', 'sectionTitle'))
        self.figlist = QListWidget()
        self.figlist.setObjectName('figureList')
        self.figlist.setAccessibleName('Daftar berkas grafik')
        self.figlist.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.figlist.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.figlist.currentRowChanged.connect(self._show_figure)
        rail_layout.addWidget(self.figlist, 1)
        layout.addWidget(rail, 1)

        stage = QFrame()
        stage.setObjectName('figureStage')
        stage_layout = QVBoxLayout(stage)
        stage_layout.setContentsMargins(12, 12, 12, 12)
        stage_layout.setSpacing(8)
        stage_layout.addWidget(label('Pratinjau grafik', 'sectionTitle'))
        self.figure = FigurePreview()
        stage_layout.addWidget(self.figure, 1)
        self.figure_caption = label(role='fileCaption', wrap=True)
        self.figure_caption.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        stage_layout.addWidget(self.figure_caption)
        layout.addWidget(stage, 4)
        return page

    def _build_files_tab(self):
        page, layout = self._tab_page()
        layout.addWidget(label('Pilih berkas', 'sectionLabel'))
        self.filelist = QListWidget()
        self.filelist.setAccessibleName('Daftar berkas JSON dan CSV')
        self.filelist.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.filelist.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.filelist.setMaximumHeight(132)
        self.filelist.currentRowChanged.connect(self._show_data_file)
        layout.addWidget(self.filelist)
        self.filepreview = QPlainTextEdit()
        self.filepreview.setReadOnly(True)
        self.filepreview.setAccessibleName('Isi berkas terpilih')
        self.filepreview.setPlaceholderText('Pilih berkas untuk melihat isinya')
        layout.addWidget(self.filepreview, 1)
        return page

    def settings(self):
        return Settings(
            mode=self.mode.currentData(), gas=self.gas.currentData(),
            run_name=self.runid.text().strip(), root=ROOT,
            output_root=self._output_root or None,
        )

    def _choose_output_folder(self):
        if self._job is not None:
            return
        chosen = QFileDialog.getExistingDirectory(
            self, 'Pilih folder penyimpanan hasil', self._output_root or str(ROOT),
        )
        if not chosen:
            return
        try:
            folder = Path(chosen).resolve(strict=True)
            with TemporaryFile(dir=folder):
                pass
        except (OSError, RuntimeError) as error:
            QMessageBox.warning(
                self, 'Folder tidak bisa ditulisi', f'Pilih folder lain.\n\n{error}',
            )
            return
        self._output_root = str(folder)
        self._preferences.setValue('outputFolder', self._output_root)
        self._preferences.sync()
        self._refresh_current()
        if self._preferences.status() != QSettings.Status.NoError:
            QMessageBox.warning(
                self, 'Pilihan folder belum bisa disimpan',
                'Folder ini berlaku untuk sesi sekarang. Pilih lagi saat aplikasi dibuka ulang.',
            )

    def _update_mode_note(self):
        self.mode_note.setText(
            'Quick memakai sebagian data dan konfigurasi untuk pratinjau'
            if self.mode.currentData() == 'quick'
            else 'Full memproses rekaman dan eksperimen sesuai rubrik EAS'
        )

    def _setting_changed(self):
        mode = self.mode.currentData().upper()
        gas = self.gas.currentData().upper()
        self.runid.setText(f'RUN_{mode}_{gas}')
        self._update_mode_note()
        self._refresh_current()

    def _choose(self, current, previous):
        if current is None:
            return
        data = current.data(0, Qt.ItemDataRole.UserRole)
        if not data:
            return
        part, step, description, name = data
        self.selected = (part, step)
        context = SECTIONS[part][0] if part in SECTIONS else {
            'audit': 'Dataset UCI', 'bonus': 'Bonus · UCI 270', 'export': 'Keluaran eksperimen',
        }[part]
        self.context_label.setText(context)
        self.title.setText(name)
        self.description.setText(description)
        self.run_step.setText({
            'audit': 'Periksa dataset', 'bonus': 'Jalankan bonus', 'export': 'Validasi hasil',
        }.get(part, 'Jalankan langkah'))
        self.run_part.setVisible(part in SECTIONS)
        self._refresh_current()

    def _set_status(self, state, text):
        self.status.setProperty('state', state)
        self.status.setText(text)
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)

    def _result_path(self):
        config = self.settings()
        part, step = self.selected
        if part in ('audit', 'export'):
            return config.run_path
        if part == '1':
            from .part1 import SLUGS
            return config.run_path / 'part1' / SLUGS[step]
        base = config.run_path / ('bonus' if part == 'bonus' else 'part' + part)
        if step:
            matches = sorted(base.glob(step.replace('.', '_') + '_*'))
            if matches:
                return matches[0]
        return base

    def _completion_file(self, folder):
        part, step = self.selected
        if part == '1' or (step and part in ('2', '3', '4') and folder.name.startswith(part + '_')):
            return folder / 'metrics.json'
        return folder / {
            'export': 'final_summary.json',
            'audit': 'dataset_audit.json',
            '2': 'part2_metrics.json',
            '3': 'part3_results.json',
            '4': 'part4_preprocessing.json' if step == '4.1' else 'part4_results.json',
            'bonus': 'bonus_results.json',
        }[part]

    def _refresh_current(self):
        try:
            folder = self._result_path()
            files = sorted(folder.rglob('*'))
            has_result = self._completion_file(folder).is_file()
        except (OSError, ValueError) as error:
            invalid_run_id = isinstance(error, ValueError)
            self._set_run_id_state(invalid_run_id)
            self._set_status('error', 'Run ID belum valid' if invalid_run_id else 'Folder tidak bisa dibaca')
            self.summary_title.setText('Hasil tidak dapat dibuka')
            self.summary_detail.setText(
                'Gunakan huruf, angka, garis bawah, atau tanda hubung pada Run ID'
                if invalid_run_id else f'Pilih folder hasil yang bisa diakses.\n{error}'
            )
            self._show_artifacts(None, [], [])
            return

        self._set_run_id_state(False)
        self._artifact_folder = folder
        figures = [path for path in files if path.suffix.lower() == '.png' and path.is_file()]
        data = [path for path in files if path.suffix.lower() in ('.json', '.csv') and path.is_file()]
        if has_result:
            self._set_status('ready', 'Hasil tersimpan')
            self.summary_title.setText('Keluaran tersimpan')
            if figures and data:
                summary = 'Buka tab Grafik atau JSON dan CSV untuk memeriksa hasil yang sudah tersimpan'
            elif figures:
                summary = 'Buka tab Grafik untuk memeriksa hasil yang sudah tersimpan'
            elif data:
                summary = 'Buka tab JSON dan CSV untuk memeriksa berkas yang sudah tersimpan'
            else:
                summary = 'Buka folder hasil untuk memeriksa keluaran langkah ini'
        elif figures or data:
            self._set_status('idle', 'Hasil belum lengkap')
            self.summary_title.setText('Sebagian keluaran tersedia')
            summary = 'Berkas sudah ada, tetapi penanda hasil langkah ini belum ditemukan'
        else:
            self._set_status('idle', 'Belum dijalankan')
            self.summary_title.setText('Belum ada keluaran')
            summary = f'Pilih {self.run_step.text()} untuk memulai Run ID ini'

        self.summary_detail.setText(summary)
        self._show_artifacts(folder, figures, data)

    def _set_run_id_state(self, invalid):
        self.runid.setProperty('invalid', invalid)
        self.runid.style().unpolish(self.runid)
        self.runid.style().polish(self.runid)
        self.open_dir.setEnabled(not invalid)

    def _show_artifacts(self, folder, figures, data):
        self.fig_files, self.data_files = figures, data
        self.figure_count.setText(str(len(figures)))
        self.file_count.setText(str(len(data)))
        for widget, files in ((self.figlist, figures), (self.filelist, data)):
            with QSignalBlocker(widget):
                widget.clear()
                for path in files:
                    relative = path.relative_to(folder).as_posix()
                    item = QListWidgetItem(relative)
                    item.setToolTip(relative)
                    widget.addItem(item)
            if files:
                widget.setCurrentRow(0)
        if not figures:
            self.figure.show_message('Belum ada grafik untuk langkah ini')
            self.figure_caption.clear()
            self.figure_caption.setToolTip('')
        if not data:
            self.filepreview.clear()
            self.filepreview.setPlaceholderText('Belum ada berkas JSON atau CSV untuk langkah ini')

    def _show_figure(self, row):
        if not 0 <= row < len(self.fig_files):
            return
        source = self.fig_files[row]
        caption = source.relative_to(self._artifact_folder).as_posix()
        self.figure_caption.setText(caption)
        self.figure_caption.setToolTip(caption)
        pixmap = QPixmap(str(source))
        if pixmap.isNull():
            self.figure.show_message('Grafik tidak bisa dibaca. Periksa PNG di folder hasil.')
        else:
            self.figure.show_image(pixmap, caption)

    def _show_data_file(self, row):
        if not 0 <= row < len(self.data_files):
            return
        source = self.data_files[row]
        try:
            with source.open('r', encoding='utf8', errors='replace') as reader:
                self.filepreview.setPlainText(reader.read(18000))
        except OSError as error:
            self.filepreview.setPlainText(f'Berkas tidak bisa dibaca. Periksa folder hasil.\n{error}')

    def _set_busy(self, busy):
        for control in (
            self.run_step, self.run_part, self.run_all, self.export_step,
            self.runid, self.mode, self.gas, self.tree, self.choose_output,
        ):
            control.setEnabled(not busy)
        if busy:
            self._set_status('running', f'Sedang memproses · {self.mode.currentText()}')
            self.summary_detail.setText('Buka Log proses untuk mengikuti tahap yang sedang berjalan')

    def _start(self,part,step):
        # Never call isRunning() on an already deleted C++ QThread wrapper.
        # Keep one active job until its finished signal is handled in the GUI.
        if self._job is not None:
            self.log.appendPlainText('Tunggu proses aktif selesai sebelum memulai langkah lain.')
            return
        try:settings=self.settings()
        except Exception as e:QMessageBox.warning(self,'Pengaturan eksperimen',str(e));return
        if part=='all' and settings.mode=='full':
            ret=QMessageBox.question(self,'Jalankan eksperimen Full',
                'Mode Full mencakup 45 konfigurasi P2 dan tiga model PINN waktu kontinu.\n'
                'Proses ini bisa memakai banyak CPU, RAM, dan ruang penyimpanan. Lanjutkan?')
            if ret!=QMessageBox.Yes:return
        # Warn before invalidating previously completed dependent stages.
        try:
            out = settings.output
            with TemporaryFile(dir=out):
                pass
        except OSError as error:
            self.tabs.setCurrentIndex(0)
            self._set_status('error', 'Folder hasil tidak bisa ditulisi')
            self.summary_detail.setText('Gunakan Pilih folder untuk mengganti lokasi penyimpanan')
            QMessageBox.warning(self, 'Ganti folder hasil', str(error))
            return
        downstream=[]
        if part=='1' and step in (None,'1.1','1.3'):
            if (out/'part2'/'part2_metrics.json').exists():downstream.append('Bagian 2')
            if (out/'part3'/'part3_results.json').exists():downstream.append('Bagian 3')
        elif part=='2' and (out/'part3'/'part3_results.json').exists():
            downstream.append('Bagian 3')
        elif part=='4' and step=='4.1' and (out/'part4'/'part4_results.json').exists():
            downstream.append('Bagian 4.2–4.6')
        if downstream:
            ret=QMessageBox.question(self,'Hitung ulang prasyarat',
                'Hasil lama akan disimpan di history. Setelah proses ini, jalankan ulang '
                +', '.join(downstream)+' agar menggunakan prasyarat terbaru. Lanjutkan?')
            if ret!=QMessageBox.Yes:return
        self.tabs.setCurrentIndex(3)
        target = step or (SECTIONS[part][0] if part in SECTIONS else {
            'all': 'Semua bagian utama', 'audit': 'Dataset UCI',
            'bonus': 'Bonus B1–B3', 'export': 'Validasi hasil',
        }[part])
        self.log.appendPlainText(f'\nMulai: {target} · {settings.mode.capitalize()} · {settings.gas}')
        self._outcome=None
        self._set_busy(True)
        thread=QThread(self)
        worker=Worker(settings,part,step)
        self._job=thread;self._worker=worker
        worker.moveToThread(thread)
        thread.started.connect(worker.execute)
        worker.logged.connect(self.log.appendPlainText)
        worker.finished.connect(self._done)
        worker.failed.connect(self._failed)
        worker.finished.connect(thread.quit)
        worker.failed.connect(thread.quit)
        thread.finished.connect(worker.deleteLater)
        thread.finished.connect(self._thread_finished)
        thread.finished.connect(thread.deleteLater)
        thread.start()

    @Slot(object)
    def _done(self,result):
        # Result arrived, but thread cleanup is not finished yet.
        self._outcome=(True,result)
        self.log.appendPlainText('Keluaran tersimpan. Menyelesaikan proses.')

    @Slot(str)
    def _failed(self,trace):
        self._outcome=(False,trace)
        self.log.appendPlainText('\nProses gagal\n' + trace)

    @Slot()
    def _thread_finished(self):
        # This slot executes on the GUI thread, before allowing another click.
        outcome=self._outcome
        self._job=None
        self._worker=None
        self._outcome=None
        self._set_busy(False)
        try:
            self._refresh_current()
        except Exception:
            self.log.appendPlainText(traceback.format_exc())
        if outcome and outcome[0]:
            self.log.appendPlainText('Langkah berikutnya dapat dijalankan.')
            self.tabs.setCurrentIndex(0)
        else:
            self._set_status('error', 'Proses gagal')
            self.summary_detail.setText('Periksa Log proses, lalu jalankan ulang langkah ini')
            self.tabs.setCurrentIndex(3)
            QMessageBox.critical(self,'Proses gagal',
                'Periksa Log proses untuk melihat penyebabnya, lalu jalankan ulang langkah ini.')

    def closeEvent(self,event):
        if self._job is not None:
            QMessageBox.information(self,'Eksperimen masih berjalan',
                'Proses masih berjalan. Tutup aplikasi setelah selesai agar output tidak rusak.')
            event.ignore()
        else:
            super().closeEvent(event)

    def _run_selected(self):
        part,step=self.selected
        self._start(part,step)

    def _run_part(self):
        part,_=self.selected
        self._start(part,None)

    def _export_selected(self):
        try:
            settings=self.settings();part,step=self.selected
            if part=='export':export='all'
            elif part=='audit':export='all'
            elif part=='1':export='part1/'+__import__('eas_app.part1',fromlist=['SLUGS']).SLUGS[step]
            else:export='part'+part if part in ('2','3','4') else 'bonus'
            path=export_folder(settings,export)
            QMessageBox.information(self,'ZIP tersimpan',f'Berkas ekspor tersimpan di:\n{path}')
        except Exception as e:QMessageBox.warning(self,'Ekspor gagal',str(e))

    def _open_output(self):
        try:
            directory = self.settings().output
            if sys.platform == 'win32':
                os.startfile(str(directory))
            else:
                opener = 'open' if sys.platform == 'darwin' else 'xdg-open'
                subprocess.Popen([opener, str(directory)])
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, 'Folder tidak bisa dibuka', str(error))


def main():
    app=QApplication(sys.argv)
    app.setStyle('Fusion')
    app.setApplicationName('EAS SPS PINN Laboratory')
    studio=Studio();studio.show()
    return app.exec()

if __name__=='__main__':sys.exit(main())
