"""Visual settings for the Qt experiment workspace."""

WORKSPACE_STYLE = """
QWidget {
    color: #192824;
    font-family: "Segoe UI";
    font-size: 14px;
}
QMainWindow, QWidget#workspace {
    background: #edf1ef;
}
QFrame#sidebar {
    background: #f9faf9;
    border-right: 1px solid #d0dbd7;
}
QFrame#divider {
    background: #d0dbd7;
}
QLabel {
    background: transparent;
}
QLabel#brand {
    font-size: 23px;
    font-weight: 600;
}
QLabel#pageTitle {
    font-size: 32px;
    font-weight: 600;
}
QLabel#sectionTitle {
    font-size: 16px;
    font-weight: 600;
}
QLabel#summaryTitle {
    font-size: 20px;
    font-weight: 600;
}
QLabel#contextLabel, QLabel#sectionLabel {
    color: #344f48;
    font-size: 13px;
    font-weight: 600;
}
QLabel#subtle, QLabel#fieldLabel {
    color: #425750;
}
QLabel#hint, QLabel#fileCaption {
    color: #51635d;
    font-size: 12px;
}
QLabel#fileCaption, QPlainTextEdit {
    font-family: "Consolas";
}
QLabel#statusLabel {
    background: #f5f8f6;
    color: #314c44;
    border: 1px solid #c8d4cd;
    border-radius: 6px;
    padding: 4px 8px;
    font-size: 13px;
    font-weight: 600;
}
QLabel#statusLabel[state="ready"] {
    background: #edf5ef;
    color: #174c3b;
    border-color: #bfd3c7;
}
QLabel#statusLabel[state="running"] {
    background: #f0f3e8;
    color: #3a4d24;
    border-color: #c9d2b6;
}
QLabel#statusLabel[state="error"] {
    background: #f7e5e0;
    color: #832d20;
    border-color: #dbb5ab;
}
QLabel#countValue {
    color: #21362f;
    font-family: "Consolas";
    font-size: 32px;
    font-weight: 600;
    min-width: 112px;
    padding-top: 4px;
}
QLabel#countLabel {
    color: #425750;
    font-size: 13px;
    padding-bottom: 4px;
}
QFrame#outputFolder {
    background: #f6f8f7;
    border: 1px solid #d7dfdb;
    border-radius: 8px;
}
QLineEdit, QComboBox {
    background: #ffffff;
    border: 1px solid #748982;
    border-radius: 8px;
    min-height: 32px;
    padding: 0 8px;
    selection-background-color: #1e5b4e;
    selection-color: #ffffff;
}
QComboBox {
    padding-right: 24px;
}
QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 24px;
    border: 0;
}
QLineEdit:focus, QComboBox:focus {
    border: 2px solid #236458;
    padding-left: 7px;
}
QLineEdit[invalid="true"] {
    border-color: #a13e31;
}
QLineEdit:disabled, QComboBox:disabled {
    background: #e7ece9;
    color: #52635d;
}
QComboBox QAbstractItemView {
    background: #ffffff;
    selection-background-color: #dcebe4;
    selection-color: #192824;
    border: 1px solid #748982;
}
QTreeWidget, QListWidget, QPlainTextEdit {
    selection-background-color: #dcebe4;
    selection-color: #192824;
}
QTreeWidget#workflow {
    background: #f9faf9;
    border: 1px solid transparent;
    border-radius: 8px;
    outline: 0;
}
QTreeWidget#workflow:focus {
    border-color: #236458;
}
QTreeWidget::item {
    height: 32px;
    color: #354e46;
    border: 1px solid transparent;
    border-radius: 8px;
    padding-left: 4px;
}
QTreeWidget::item:hover {
    background: #ebf1ee;
}
QTreeWidget::item:selected, QListWidget::item:selected {
    background: #dcebe4;
    color: #192824;
    border-color: #748982;
}
QPushButton {
    background: #ffffff;
    border: 1px solid #748982;
    border-radius: 8px;
    padding: 0 12px;
    min-height: 36px;
    font-weight: 600;
}
QPushButton:hover {
    background: #e9f1ed;
}
QPushButton:pressed {
    background: #dce9e3;
}
QPushButton:focus {
    border: 2px solid #236458;
}
QPushButton#primaryAction {
    background: #1e5b4e;
    border: 2px solid #1e5b4e;
    color: #ffffff;
}
QPushButton#primaryAction:hover {
    background: #174c40;
}
QPushButton#primaryAction:pressed {
    background: #113d33;
}
QPushButton#primaryAction:focus {
    border: 2px solid #112923;
}
QPushButton:disabled, QPushButton#primaryAction:disabled {
    background: #e4ebe7;
    color: #52635d;
    border: 1px solid #b7c5bf;
}
QPushButton#utilityAction {
    background: transparent;
    border-color: transparent;
    color: #344f48;
    text-align: left;
}
QPushButton#utilityAction:hover {
    background: #ebf1ee;
}
QPushButton#utilityAction:focus {
    border-color: #236458;
}
QTabWidget::pane {
    background: #ffffff;
    border: 1px solid #d0dbd7;
    border-radius: 12px;
    top: -1px;
}
QTabBar::tab {
    color: #425750;
    min-height: 36px;
    padding: 0 16px;
    border: 1px solid transparent;
    border-bottom: 2px solid transparent;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    margin-right: 4px;
}
QTabBar::tab:hover {
    background: #e5ede9;
}
QTabBar::tab:selected {
    background: #ffffff;
    color: #193d34;
    border-color: #d0dbd7;
    border-bottom-color: #236458;
    font-weight: 600;
}
QTabBar::tab:focus {
    border-color: #236458;
}
QFrame#artifactRail {
    background: #f5f7f6;
    border: 1px solid #d5dfdb;
    border-radius: 8px;
}
QFrame#figureStage {
    background: #ffffff;
}
QLabel#figurePreview {
    color: #425750;
    background: #ffffff;
    padding: 12px;
}
QLabel#fileCaption {
    color: #425750;
    border-top: 1px solid #d7dfdb;
    padding-top: 4px;
}
QListWidget {
    background: #f5f7f6;
    border: 1px solid #748982;
    border-radius: 8px;
    outline: 0;
    padding: 4px;
}
QListWidget:focus, QPlainTextEdit:focus {
    border-color: #236458;
}
QListWidget#figureList {
    background: transparent;
    border-color: transparent;
    padding: 0;
}
QListWidget#figureList:focus {
    border-color: #236458;
}
QListWidget::item {
    min-height: 32px;
    border: 1px solid transparent;
    border-radius: 6px;
    padding-left: 6px;
}
QListWidget::item:hover {
    background: #ebf1ee;
}
QPlainTextEdit {
    background: #f5f7f6;
    color: #283d36;
    font-size: 13px;
    border: 1px solid #748982;
    border-radius: 8px;
    padding: 8px;
}
QScrollArea#summaryScroll, QWidget#summaryBody {
    border: 0;
    background: #ffffff;
}
QScrollBar:vertical, QScrollBar:horizontal {
    background: #e9eeeb;
    border-radius: 6px;
    margin: 0;
}
QScrollBar:vertical {
    width: 12px;
}
QScrollBar:horizontal {
    height: 12px;
}
QScrollBar::handle {
    background: #748982;
    border: 2px solid #e9eeeb;
    border-radius: 6px;
    min-height: 32px;
    min-width: 32px;
}
QScrollBar::handle:hover {
    background: #546d63;
}
QScrollBar::add-line, QScrollBar::sub-line {
    width: 0;
    height: 0;
}
QScrollBar::add-page, QScrollBar::sub-page {
    background: transparent;
}
QToolTip {
    color: #ffffff;
    background: #283d36;
    border: 1px solid #283d36;
    padding: 4px;
}
"""
