# -*- coding: utf-8 -*-
"""MC-Launcher —— PCL 风格的 Minecraft 启动器。"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
import traceback

import minecraft_launcher_lib as mll
import requests
from shiboken6 import isValid
from PySide6.QtCore import (QObject, QRunnable, Qt, QThreadPool, QUrl, Signal, Slot)
from PySide6.QtGui import (QDesktopServices, QFont, QImage, QPixmap, QTextCursor)
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
    QFrame, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMainWindow, QMessageBox, QPlainTextEdit, QProgressBar,
    QPushButton, QScrollArea, QStackedWidget, QTabWidget, QVBoxLayout, QWidget,
)

import launcher_core as core

APP_TITLE = core.APP_TITLE
APP_VERSION = core.APP_VERSION


# ==================== 主题 ====================
PALETTES = {
    "light": {
        "bg": "#F2F5FA", "sidebar": "#FFFFFF", "card": "#FFFFFF",
        "titlebar": "#FFFFFF", "text": "#1F2937", "muted": "#6B7280",
        "accent": "#2B7FFF", "accent_hover": "#1B6BE8", "accent_text": "#FFFFFF",
        "border": "#E5EAF2", "input": "#FFFFFF", "hover": "#F3F6FB",
        "active": "#E8F1FF", "log_bg": "#F8FAFD", "danger": "#E5484D",
        "danger_hover": "#C93C40", "shadow": " rgba(0,0,0,8) ",
    },
    "dark": {
        "bg": "#151922", "sidebar": "#1C212C", "card": "#222837",
        "titlebar": "#1C212C", "text": "#E5E9F0", "muted": "#9AA5B5",
        "accent": "#4C9AFF", "accent_hover": "#6BAEFF", "accent_text": "#0B1220",
        "border": "#333B4C", "input": "#191E29", "hover": "#2A3140",
        "active": "#233A5C", "log_bg": "#121620", "danger": "#F87171",
        "danger_hover": "#DC5555", "shadow": " rgba(0,0,0,30) ",
    },
}

BASE_QSS = """
* { box-sizing: border-box; }
QWidget {
    background: @bg;
    color: @text;
    font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif;
    font-size: 13px;
}
QLabel { background: transparent; }
QMainWindow { background: @bg; border: 1px solid @border; border-radius: 10px; }

/* 标题栏 */
QFrame#titleBar { background: @titlebar; border-bottom: 1px solid @border; }
QLabel#appName { font-size: 14px; font-weight: bold; }
QLabel#appVersion { color: @muted; font-size: 11px; }
QPushButton#titleBtn {
    background: transparent; border: none; border-radius: 6px;
    font-size: 15px; min-width: 34px; max-width: 34px;
    min-height: 30px; max-height: 30px; color: @muted;
}
QPushButton#titleBtn:hover { background: @hover; color: @text; }
QPushButton#closeBtn:hover { background: @danger; color: #FFFFFF; }

/* 侧边栏 */
QFrame#sidebar { background: @sidebar; border-right: 1px solid @border; }
QLabel#sideBrand { font-size: 20px; font-weight: bold; color: @accent; padding-left: 6px; }
QLabel#sideSub { color: @muted; font-size: 11px; padding-left: 7px; }
QPushButton#navButton {
    background: transparent; border: none; border-radius: 8px;
    text-align: left; padding: 11px 14px; color: @muted; font-size: 14px;
}
QPushButton#navButton:hover { background: @hover; color: @text; }
QPushButton#navButton:checked {
    background: @active; color: @accent; font-weight: bold;
}
QLabel#sideFooter { color: @muted; font-size: 11px; padding: 6px; }

/* 卡片 */
QFrame#card, QFrame#heroCard {
    background: @card; border: 1px solid @border; border-radius: 12px;
}
QLabel#cardTitle { font-size: 15px; font-weight: bold; }
QLabel#cardSub { color: @muted; font-size: 12px; }
QLabel#muted { color: @muted; font-size: 12px; }
QLabel#heroTitle { font-size: 22px; font-weight: bold; }
QLabel#heroSub { color: @muted; font-size: 13px; }
QLabel#sectionTitle { font-size: 13px; font-weight: bold; color: @muted; }
QLabel#badge {
    color: @accent; background: @active; border-radius: 5px;
    padding: 3px 8px; font-size: 11px;
}
QLabel#bigNumber { font-size: 18px; font-weight: bold; color: @accent; }

/* 资源卡片（Mod / 光影 / 资源包搜索结果） */
QFrame#modCard {
    background: @card; border: 1px solid @border; border-radius: 10px;
}
QFrame#modCard:hover { border: 1px solid @accent; }
QLabel#modTitle { font-size: 13px; font-weight: bold; }
QLabel#modIcon {
    background: @active; color: @accent; border-radius: 8px;
    font-size: 20px; font-weight: bold; qproperty-alignment: AlignCenter;
}
QPushButton#cardDownload { min-width: 76px; padding: 6px 12px; }

/* 控件 */
QLineEdit, QComboBox, QListWidget, QPlainTextEdit {
    background: @input; border: 1px solid @border; border-radius: 8px;
    padding: 7px 10px; color: @text; selection-background-color: @accent;
}
QLineEdit:focus, QComboBox:focus, QListWidget:focus { border: 1px solid @accent; }
QComboBox::drop-down { border: none; width: 22px; }
QComboBox QAbstractItemView {
    background: @card; color: @text; border: 1px solid @border;
    border-radius: 8px; padding: 4px; selection-background-color: @active;
}
QListWidget { padding: 4px; }
QListWidget::item { border-radius: 7px; padding: 7px 9px; }
QListWidget::item:hover { background: @hover; }
QListWidget::item:selected { background: @active; color: @accent; }
QPlainTextEdit#logView {
    font-family: Consolas, "Microsoft YaHei UI", monospace; font-size: 12px;
    background: @log_bg;
}

QPushButton {
    background: @hover; border: 1px solid @border; border-radius: 8px;
    padding: 8px 16px; color: @text;
}
QPushButton:hover { background: @border; }
QPushButton:disabled { color: @muted; background: @hover; }
QPushButton#primaryButton, QPushButton#launchButton {
    background: @accent; color: @accent_text; border: none; font-weight: bold;
}
QPushButton#primaryButton:hover, QPushButton#launchButton:hover { background: @accent_hover; }
QPushButton#launchButton {
    font-size: 18px; min-height: 58px; border-radius: 12px;
}
QPushButton#launchButton:disabled { background: @border; color: @muted; }
QPushButton#dangerButton { background: transparent; color: @danger; border: 1px solid @border; }
QPushButton#dangerButton:hover { background: @danger; color: #FFFFFF; border: none; }
QPushButton#linkButton { background: transparent; border: none; color: @accent; padding: 3px 6px; }
QPushButton#linkButton:hover { background: @active; }

QProgressBar {
    background: @border; border: none; border-radius: 5px; height: 8px;
    text-align: center; color: transparent;
}
QProgressBar::chunk { background: @accent; border-radius: 5px; }

QTabWidget::pane { border: 1px solid @border; border-radius: 8px; background: @card; }
QTabBar::tab {
    background: transparent; color: @muted; padding: 8px 18px;
    border-bottom: 2px solid transparent;
}
QTabBar::tab:selected { color: @accent; font-weight: bold; border-bottom: 2px solid @accent; }
QScrollArea { border: none; background: transparent; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: @border; border-radius: 5px; min-height: 24px; }
QScrollBar::handle:vertical:hover { background: @muted; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QMessageBox, QDialog { background: @bg; color: @text; }
"""


def build_qss(theme: str) -> str:
    qss = BASE_QSS
    for key, value in PALETTES.get(theme, PALETTES["light"]).items():
        qss = qss.replace(f"@{key}", value)
    return qss


# ==================== 后台任务 ====================
class WorkerSignals(QObject):
    log = Signal(str)
    progress = Signal(int, int)
    result = Signal(object)
    error = Signal(str)
    finished = Signal()


class Worker(QRunnable):
    def __init__(self, fn):
        super().__init__()
        self.fn = fn
        self.signals = WorkerSignals()

    @Slot()
    def run(self):
        try:
            self.fn(self.signals)
        except RuntimeError:
            # 窗口关闭后信号对象已销毁，忽略后台任务的收尾噪音
            return
        except Exception as exc:
            try:
                self.signals.error.emit(f"{type(exc).__name__}: {exc}")
            except RuntimeError:
                return
        finally:
            try:
                self.signals.finished.emit()
            except RuntimeError:
                pass


# ==================== 标题栏 ====================
class TitleBar(QFrame):
    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.setObjectName("titleBar")
        self.setFixedHeight(46)
        self._drag_pos = None

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.win.pos()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_pos and event.buttons() & Qt.LeftButton:
            self.win.move(event.globalPosition().toPoint() - self._drag_pos)
        super().mouseMoveEvent(event)

    def mouseDoubleClickEvent(self, _event):
        self.win.toggle_maximize()

    def build(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 8, 0)
        layout.setSpacing(8)
        logo = QLabel("◆")
        logo.setObjectName("sideBrand")
        layout.addWidget(logo)
        name = QLabel(APP_TITLE)
        name.setObjectName("appName")
        layout.addWidget(name)
        ver = QLabel(f"v{APP_VERSION}")
        ver.setObjectName("appVersion")
        layout.addWidget(ver)
        layout.addStretch()

        self.theme_btn = QPushButton("◐")
        self.theme_btn.setObjectName("titleBtn")
        self.theme_btn.setToolTip("切换明暗主题")
        self.theme_btn.clicked.connect(self.win.toggle_theme)
        layout.addWidget(self.theme_btn)

        for text, slot, object_name in (
            ("─", self.win.showMinimized, "titleBtn"),
            ("□", self.win.toggle_maximize, "titleBtn"),
            ("✕", self.win.close, "closeBtn"),
        ):
            btn = QPushButton(text)
            btn.setObjectName(object_name)
            btn.clicked.connect(slot)
            layout.addWidget(btn)


# ==================== 通用组件 ====================
def make_card(title: str = "", subtitle: str = "") -> tuple[QFrame, QVBoxLayout]:
    frame = QFrame()
    frame.setObjectName("card")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(20, 16, 20, 16)
    layout.setSpacing(10)
    if title:
        head = QHBoxLayout()
        head.setSpacing(10)
        label = QLabel(title)
        label.setObjectName("cardTitle")
        head.addWidget(label)
        if subtitle:
            sub = QLabel(subtitle)
            sub.setObjectName("cardSub")
            head.addWidget(sub, 1)
        else:
            head.addStretch()
        layout.addLayout(head)
    return frame, layout


def clear_layout(layout) -> None:
    """清空布局中的所有控件。"""
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.deleteLater()
            continue
        child = item.layout()
        if child is not None:
            clear_layout(child)


def memory_options() -> list[tuple[str, int]]:
    values = [512, 1024, 1536, 2048, 3072, 4096, 6144, 8192,
              12288, 16384, 24576, 32768]
    return [(f"{v / 1024:g} GB", v) for v in values]


def set_combo_memory(combo: QComboBox, value_mb: int):
    index = combo.findData(int(value_mb))
    combo.setCurrentIndex(index if index >= 0 else combo.findData(4096))


# ==================== 启动页 ====================
class LaunchPage(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 22)
        root.setSpacing(16)

        hero = QFrame()
        hero.setObjectName("heroCard")
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(26, 22, 26, 22)
        hero_layout.setSpacing(14)

        head = QHBoxLayout()
        title = QLabel("准备启程")
        title.setObjectName("heroTitle")
        head.addWidget(title)
        self.account_chip = QPushButton("")
        self.account_chip.setObjectName("linkButton")
        self.account_chip.clicked.connect(lambda: win.switch_page(4))
        head.addStretch()
        head.addWidget(self.account_chip)
        hero_layout.addLayout(head)

        sub = QLabel("选择游戏版本与账户，点击启动。首次启动会自动下载所需文件。")
        sub.setObjectName("heroSub")
        hero_layout.addWidget(sub)

        row = QHBoxLayout()
        row.setSpacing(10)
        row.addWidget(QLabel("游戏版本"))
        self.version_combo = QComboBox()
        self.version_combo.setMinimumWidth(220)
        row.addWidget(self.version_combo, 1)
        row.addWidget(QLabel("加载器"))
        self.loader_combo = QComboBox()
        self.loader_combo.setMinimumWidth(130)
        row.addWidget(self.loader_combo)
        manage = QPushButton("版本管理")
        manage.clicked.connect(lambda: win.switch_page(1))
        row.addWidget(manage)
        hero_layout.addLayout(row)

        self.launch_btn = QPushButton("启动游戏")
        self.launch_btn.setObjectName("launchButton")
        self.launch_btn.clicked.connect(self.on_launch)
        hero_layout.addWidget(self.launch_btn)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        hero_layout.addWidget(self.progress)

        self.status = QLabel("就绪")
        self.status.setObjectName("muted")
        hero_layout.addWidget(self.status)
        root.addWidget(hero)

        bottom = QHBoxLayout()
        bottom.setSpacing(16)

        settings_card, settings_layout = make_card("运行设置")
        mem_row = QHBoxLayout()
        mem_row.addWidget(QLabel("分配内存"))
        self.memory_combo = QComboBox()
        for label, value in memory_options():
            self.memory_combo.addItem(label, value)
        set_combo_memory(self.memory_combo, win.cfg.get("memory_mb", 4096))
        self.memory_combo.currentIndexChanged.connect(self.save_settings)
        mem_row.addWidget(self.memory_combo, 1)
        settings_layout.addLayout(mem_row)

        java_row = QHBoxLayout()
        java_row.addWidget(QLabel("Java 路径"))
        self.java_edit = QLineEdit(win.cfg.get("java_path", ""))
        self.java_edit.setPlaceholderText("留空则自动查找")
        self.java_edit.editingFinished.connect(self.save_settings)
        java_row.addWidget(self.java_edit, 1)
        browse = QPushButton("浏览")
        browse.setFixedWidth(70)
        browse.clicked.connect(self.pick_java)
        java_row.addWidget(browse)
        settings_layout.addLayout(java_row)
        tip = QLabel("1.21+ 需要 Java 21；内存建议 2–8 GB，不要超过物理内存的一半。")
        tip.setObjectName("muted")
        tip.setWordWrap(True)
        settings_layout.addWidget(tip)
        settings_layout.addStretch()
        bottom.addWidget(settings_card, 1)

        info_card, info_layout = make_card("游戏信息")
        self.info_labels = {}
        for key, text in (
            ("version", "当前版本"), ("loader", "加载器"),
            ("mods", "已安装 Mod"), ("dir", "游戏目录"),
        ):
            row = QHBoxLayout()
            name = QLabel(text)
            name.setObjectName("muted")
            value = QLabel("-")
            value.setWordWrap(True)
            row.addWidget(name)
            row.addWidget(value, 1)
            info_layout.addLayout(row)
            self.info_labels[key] = value
        open_dir = QPushButton("打开 .minecraft")
        open_dir.setObjectName("linkButton")
        open_dir.clicked.connect(lambda: self.win.open_folder(core.MC_DIR))
        info_layout.addWidget(open_dir)
        info_layout.addStretch()
        bottom.addWidget(info_card, 1)
        root.addLayout(bottom, 1)

    def refresh(self):
        versions = core.installed_versions()
        current = self.win.cfg.get("selected_version", "")
        self.version_combo.clear()
        if versions:
            for item in versions:
                self.version_combo.addItem(item["id"], item["id"])
            if current and self.version_combo.findData(current) >= 0:
                self.version_combo.setCurrentIndex(self.version_combo.findData(current))
        else:
            self.version_combo.addItem("尚未安装版本，请到「版本选择」安装", "")

        self.loader_combo.clear()
        for loader in core.LOADERS:
            self.loader_combo.addItem(core.LOADER_NAMES[loader], loader)
        selected_loader = self.win.cfg.get("selected_loader", "")
        index = self.loader_combo.findData(selected_loader)
        self.loader_combo.setCurrentIndex(max(index, 0))

        set_combo_memory(self.memory_combo, int(self.win.cfg.get("memory_mb", 4096)))
        self.java_edit.setText(self.win.cfg.get("java_path", ""))

        acc = core.current_account(self.win.cfg)
        self.account_chip.setText(
            f"当前账户：{core.account_label(acc)}" if acc else "当前账户：未登录（点击添加）")

        mods = core.list_installed_mods(core.MODS_DIR)
        self.info_labels["version"].setText(self.version_combo.currentData() or "-")
        self.info_labels["loader"].setText(
            core.LOADER_NAMES.get(self.loader_combo.currentData(), "原版"))
        self.info_labels["mods"].setText(str(len(mods)))
        self.info_labels["dir"].setText(core.MC_DIR)

    def save_settings(self):
        self.win.cfg["selected_version"] = self.version_combo.currentData() or ""
        self.win.cfg["selected_loader"] = self.loader_combo.currentData() or ""
        self.win.cfg["memory_mb"] = int(self.memory_combo.currentData() or 4096)
        self.win.cfg["java_path"] = self.java_edit.text().strip()
        self.win.save_cfg()
        self.refresh()

    def pick_java(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择 Java 可执行文件", "", "Java (java*);;所有文件 (*)")
        if path:
            self.java_edit.setText(path)
            self.save_settings()

    def on_launch(self):
        self.save_settings()
        version = self.version_combo.currentData()
        loader = self.loader_combo.currentData()
        if not version:
            QMessageBox.warning(self, "提示", "请先到「版本选择」安装一个游戏版本")
            self.win.switch_page(1)
            return
        self.win.launch_game(version, loader)


# ==================== 版本页 ====================
class VersionsPage(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 22)
        root.setSpacing(14)

        toolbar = QHBoxLayout()
        title = QLabel("版本选择")
        title.setObjectName("heroTitle")
        toolbar.addWidget(title)
        toolbar.addStretch()
        self.filter_combo = QComboBox()
        self.filter_combo.addItems(["正式版", "快照版", "全部"])
        self.filter_combo.currentIndexChanged.connect(self.refresh_online)
        toolbar.addWidget(self.filter_combo)
        refresh = QPushButton("刷新在线列表")
        refresh.clicked.connect(self.refresh_online)
        toolbar.addWidget(refresh)
        root.addLayout(toolbar)

        body = QHBoxLayout()
        body.setSpacing(16)

        installed_card, installed_layout = make_card("已安装版本", "双击可直接启动")
        self.installed_list = QListWidget()
        self.installed_list.itemDoubleClicked.connect(self.launch_selected)
        installed_layout.addWidget(self.installed_list, 1)
        actions = QHBoxLayout()
        launch = QPushButton("启动此版本")
        launch.setObjectName("primaryButton")
        launch.clicked.connect(self.launch_selected)
        remove = QPushButton("删除版本")
        remove.setObjectName("dangerButton")
        remove.clicked.connect(self.remove_selected)
        actions.addWidget(launch)
        actions.addWidget(remove)
        installed_layout.addLayout(actions)
        body.addWidget(installed_card, 1)

        online_card, online_layout = make_card("安装新版本", "选择版本后自动下载并配置")
        install_row = QHBoxLayout()
        install_row.addWidget(QLabel("加载器"))
        self.loader_combo = QComboBox()
        for loader in core.LOADERS:
            self.loader_combo.addItem(core.LOADER_NAMES[loader], loader)
        install_row.addWidget(self.loader_combo, 1)
        install = QPushButton("安装选中版本")
        install.setObjectName("primaryButton")
        install.clicked.connect(self.install_selected)
        install_row.addWidget(install)
        online_layout.addLayout(install_row)
        self.online_list = QListWidget()
        online_layout.addWidget(self.online_list, 1)
        online_layout.addWidget(QLabel("提示：安装 Forge 等加载器需要可用的 Java 环境。"))
        online_layout.itemAt(online_layout.count() - 1).widget().setObjectName("muted")
        body.addWidget(online_card, 1)

        root.addLayout(body, 1)
        self.refresh_installed()
        self.refresh_online()

    def refresh_installed(self):
        self.installed_list.clear()
        for item in core.installed_versions():
            kind = "正式版" if item["type"] == "release" else item["type"]
            widget_item = QListWidgetItem(f"{item['id']}    ·    {kind}")
            widget_item.setData(Qt.UserRole, item["id"])
            self.installed_list.addItem(widget_item)

    def refresh_online(self):
        self.online_list.clear()
        self.online_list.addItem("加载中...")
        self.online_list.setEnabled(False)
        wanted = self.filter_combo.currentIndex()

        def task(signals):
            versions = core.online_versions()
            result = [v for v in versions if (
                wanted == 2 or
                (wanted == 0 and v["type"] == "release") or
                (wanted == 1 and v["type"] == "snapshot")
            )]
            signals.result.emit(result[:120])

        self.win.run_worker(task, on_result=self._apply_online,
                            on_finished=lambda: self.online_list.setEnabled(True))

    def _apply_online(self, versions):
        self.online_list.clear()
        for item in versions:
            kind = "正式版" if item["type"] == "release" else "快照"
            widget_item = QListWidgetItem(f"{item['id']}    ·    {kind}")
            widget_item.setData(Qt.UserRole, item["id"])
            self.online_list.addItem(widget_item)

    def selected_version(self) -> str:
        item = self.installed_list.currentItem()
        return item.data(Qt.UserRole) if item else ""

    def launch_selected(self):
        version = self.selected_version()
        if not version:
            QMessageBox.information(self, "提示", "请先选择一个已安装版本")
            return
        self.win.cfg["selected_version"] = version
        self.win.save_cfg()
        self.win.switch_page(0)
        self.win.pages["launch"].refresh()
        self.win.launch_game(version, self.win.cfg.get("selected_loader", ""))

    def remove_selected(self):
        version = self.selected_version()
        if not version:
            return
        path = os.path.join(core.MC_DIR, "versions", version)
        answer = QMessageBox.warning(
            self, "确认删除",
            f"将删除版本目录：\n{path}\n\n该操作不可恢复，确定继续吗？",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if answer == QMessageBox.Yes and os.path.isdir(path):
            try:
                shutil.rmtree(path)
                self.win.log(f"[+] 已删除版本 {version}")
                self.refresh_installed()
            except Exception as exc:
                self.win.log(f"[✗] 删除版本失败: {exc}")

    def install_selected(self):
        item = self.online_list.currentItem()
        if not item or not item.data(Qt.UserRole):
            QMessageBox.information(self, "提示", "请先选择一个在线版本")
            return
        version = item.data(Qt.UserRole)
        loader = self.loader_combo.currentData()
        self.win.install_version(version, loader)


# ==================== 通用搜索结果卡片 ====================
def make_project_card(win, project: dict, on_download) -> tuple[QFrame, QLabel]:
    """PCL 风格的资源卡片：图标 + 标题 + 描述 + 标签 + 操作。"""
    card = QFrame()
    card.setObjectName("modCard")
    outer = QHBoxLayout(card)
    outer.setContentsMargins(14, 12, 14, 12)
    outer.setSpacing(12)

    icon = QLabel((project.get("title") or "?")[:1].upper())
    icon.setObjectName("modIcon")
    icon.setFixedSize(48, 48)
    outer.addWidget(icon, 0, Qt.AlignTop)

    info = QVBoxLayout()
    info.setSpacing(4)
    title = QLabel(project.get("title", "未命名"))
    title.setObjectName("modTitle")
    info.addWidget(title)

    desc = (project.get("description") or "").replace("\n", " ").strip()
    desc_label = QLabel(desc[:110] + ("…" if len(desc) > 110 else ""))
    desc_label.setObjectName("muted")
    desc_label.setWordWrap(True)
    info.addWidget(desc_label)

    badges = QHBoxLayout()
    badges.setSpacing(6)
    downloads = project.get("downloads", 0)
    texts = [f"↓ {downloads:,}", project.get("project_type", "mod")]
    for tag in texts[:2]:
        badge = QLabel(tag)
        badge.setObjectName("badge")
        badges.addWidget(badge)
    badges.addStretch()
    info.addLayout(badges)
    outer.addLayout(info, 1)

    actions = QVBoxLayout()
    actions.setSpacing(6)
    download = QPushButton("下载")
    download.setObjectName("primaryButton")
    download.clicked.connect(lambda: on_download(project))
    actions.addWidget(download)
    detail = QPushButton("详情")
    detail.setObjectName("linkButton")
    detail.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(
        f"https://modrinth.com/{project.get('project_type', 'mod')}/"
        f"{project.get('slug') or project.get('project_id', '')}")))
    actions.addWidget(detail)
    actions.addStretch()
    outer.addLayout(actions)
    return card, icon


def load_project_icons(win, hits: list[dict], icon_labels: dict) -> None:
    """后台抓取 Modrinth 图标，回到主线程显示。"""
    urls = {h["project_id"]: h.get("icon_url")
            for h in hits[:12] if h.get("icon_url")}
    if not urls:
        return

    def task(signals):
        images = {}
        for project_id, url in urls.items():
            try:
                response = requests.get(url, timeout=10)
                response.raise_for_status()
                images[project_id] = response.content
            except Exception:
                continue
        signals.result.emit(images)

    def apply(images):
        for project_id, raw in images.items():
            label = icon_labels.get(project_id)
            if label is None or not isValid(label):
                continue
            image = QImage.fromData(raw)
            if image.isNull():
                continue
            pixmap = QPixmap.fromImage(image).scaled(
                48, 48, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            label.setPixmap(pixmap)

    win.run_worker(task, on_result=apply)


# ==================== Mod 页 ====================
class ModsPage(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        self.icon_labels: dict = {}
        self.current_hits: list[dict] = []
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 22)
        root.setSpacing(14)

        search_card, search_layout = make_card("搜索 Mod", "数据来源：Modrinth")
        row = QHBoxLayout()
        self.query_edit = QLineEdit()
        self.query_edit.setPlaceholderText("关键词，如 sodium、fabric-api、iris")
        self.query_edit.returnPressed.connect(self.search)
        row.addWidget(self.query_edit, 2)
        self.version_edit = QLineEdit()
        self.version_edit.setPlaceholderText("游戏版本（留空用启动页版本）")
        row.addWidget(self.version_edit, 1)
        self.loader_combo = QComboBox()
        for loader in ["fabric", "forge", "neoforge", "quilt", ""]:
            self.loader_combo.addItem(core.LOADER_NAMES.get(loader, "不限加载器"), loader)
        row.addWidget(self.loader_combo)
        search_btn = QPushButton("搜索")
        search_btn.setObjectName("primaryButton")
        search_btn.clicked.connect(self.search)
        row.addWidget(search_btn)
        search_layout.addLayout(row)
        root.addWidget(search_card)

        result_card, result_layout = make_card("搜索结果", "点击卡片上的下载按钮即可安装")
        sort_row = QHBoxLayout()
        sort_row.addWidget(QLabel("排序"))
        self.sort_combo = QComboBox()
        self.sort_combo.addItem("下载量", "downloads")
        self.sort_combo.addItem("最近更新", "updated")
        self.sort_combo.addItem("名称", "title")
        self.sort_combo.currentIndexChanged.connect(self._resort_results)
        sort_row.addWidget(self.sort_combo)
        sort_row.addStretch()
        result_layout.addLayout(sort_row)

        self.result_scroll = QScrollArea()
        self.result_scroll.setWidgetResizable(True)
        self.result_scroll.setFrameShape(QFrame.NoFrame)
        self.result_host = QWidget()
        self.result_layout = QVBoxLayout(self.result_host)
        self.result_layout.setContentsMargins(2, 2, 6, 2)
        self.result_layout.setSpacing(8)
        self.result_layout.addStretch()
        self.result_scroll.setWidget(self.result_host)
        result_layout.addWidget(self.result_scroll, 1)
        root.addWidget(result_card, 3)

        installed_card, installed_layout = make_card("已安装 Mod", core.MODS_DIR)
        self.installed_list = QListWidget()
        installed_layout.addWidget(self.installed_list, 1)
        buttons = QHBoxLayout()
        toggle = QPushButton("启用 / 禁用")
        toggle.clicked.connect(self.toggle_selected)
        delete = QPushButton("删除")
        delete.setObjectName("dangerButton")
        delete.clicked.connect(self.delete_selected)
        import_btn = QPushButton("导入 .jar")
        import_btn.clicked.connect(self.import_mods)
        open_btn = QPushButton("打开目录")
        open_btn.setObjectName("linkButton")
        open_btn.clicked.connect(lambda: self.win.open_folder(core.MODS_DIR))
        buttons.addWidget(toggle)
        buttons.addWidget(delete)
        buttons.addWidget(import_btn)
        buttons.addStretch()
        buttons.addWidget(open_btn)
        installed_layout.addLayout(buttons)
        root.addWidget(installed_card, 2)

        self.refresh_installed()

    def refresh_installed(self):
        self.installed_list.clear()
        mods = core.list_installed_mods(core.MODS_DIR)
        for mod in mods:
            item = QListWidgetItem(("● " if mod["enabled"] else "○ ") + mod["name"])
            item.setData(Qt.UserRole, mod)
            self.installed_list.addItem(item)
        if not mods:
            self.installed_list.addItem("mods 目录为空，可以导入或下载 Mod")

    def search(self):
        query = self.query_edit.text().strip()
        if not query:
            QMessageBox.information(self, "提示", "请输入搜索关键词")
            return
        version = self.version_edit.text().strip() or \
            self.win.cfg.get("selected_version", "")
        loader = self.loader_combo.currentData()
        clear_layout(self.result_layout)
        self.result_layout.addWidget(QLabel("搜索中..."))
        self.result_layout.addStretch()

        def task(signals):
            hits = core.search_mods(query, version, loader)
            signals.result.emit((hits, version, loader))

        self.win.run_worker(task, on_result=self._apply_results)

    def _apply_results(self, payload):
        hits, version, loader = payload
        self.current_hits = hits
        self._render_cards(hits, version, loader)
        self.win.log(f"[+] 找到 {len(hits)} 个 Mod（{version or '任意版本'} / "
                     f"{core.LOADER_NAMES.get(loader, '不限加载器')}）")

    def _render_cards(self, hits, version, loader):
        clear_layout(self.result_layout)
        self.icon_labels = {}
        if not hits:
            empty = QLabel("没有找到匹配的 Mod")
            empty.setObjectName("muted")
            empty.setAlignment(Qt.AlignCenter)
            self.result_layout.addWidget(empty)
            self.result_layout.addStretch()
            return

        key = self.sort_combo.currentData()
        ordered = sorted(
            hits,
            key=lambda m: (m.get("title", "") if key == "title"
                           else str(m.get("date_modified", "")) if key == "updated"
                           else -m.get("downloads", 0)),
        )
        for mod in ordered:
            card, icon = make_project_card(
                self.win, mod,
                lambda m, v=version, l=loader: self.win.download_mod(m, v, l))
            self.result_layout.addWidget(card)
            self.icon_labels[mod["project_id"]] = icon
        self.result_layout.addStretch()
        load_project_icons(self.win, hits, self.icon_labels)

    def _resort_results(self):
        if self.current_hits:
            version = self.version_edit.text().strip() or \
                self.win.cfg.get("selected_version", "")
            self._render_cards(self.current_hits, version,
                               self.loader_combo.currentData())

    def _selected_mod(self):
        item = self.installed_list.currentItem()
        return item.data(Qt.UserRole) if item and item.data(Qt.UserRole) else None

    def toggle_selected(self):
        mod = self._selected_mod()
        if not mod:
            return
        try:
            core.toggle_mod(core.MODS_DIR, mod["name"], not mod["enabled"])
            self.win.log(f"[+] 已{'禁用' if mod['enabled'] else '启用'} {mod['name']}")
            self.refresh_installed()
        except Exception as exc:
            self.win.log(f"[✗] 操作失败: {exc}")

    def delete_selected(self):
        mod = self._selected_mod()
        if not mod:
            return
        answer = QMessageBox.question(
            self, "确认删除", f"删除 {mod['name']}？", QMessageBox.Yes | QMessageBox.No)
        if answer == QMessageBox.Yes:
            try:
                core.delete_mod(core.MODS_DIR, mod["name"])
                self.win.log(f"[+] 已删除 {mod['name']}")
                self.refresh_installed()
            except Exception as exc:
                self.win.log(f"[✗] 删除失败: {exc}")

    def import_mods(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "选择 Mod 文件", "", "Mod 文件 (*.jar);;所有文件 (*)")
        if not files:
            return
        os.makedirs(core.MODS_DIR, exist_ok=True)
        for path in files:
            try:
                shutil.copy2(path, os.path.join(core.MODS_DIR, os.path.basename(path)))
                self.win.log(f"[+] 已导入 {os.path.basename(path)}")
            except Exception as exc:
                self.win.log(f"[✗] 导入失败 {path}: {exc}")
        self.refresh_installed()


# ==================== 光影 / 资源包 ====================
class PackTab(QWidget):
    """光影包或资源包的搜索、下载、导入与管理。"""

    def __init__(self, win, title: str, project_type: str, pack_dir: str,
                 extensions: tuple[str, ...] = (".zip",), hint: str = ""):
        super().__init__()
        self.win = win
        self.title = title
        self.project_type = project_type
        self.pack_dir = pack_dir
        self.extensions = extensions
        self.icon_labels: dict = {}
        self.current_hits: list[dict] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(10)

        search_row = QHBoxLayout()
        self.query_edit = QLineEdit()
        self.query_edit.setPlaceholderText(f"搜索{title}，如 Complementary、Faithful")
        self.query_edit.returnPressed.connect(self.search)
        search_row.addWidget(self.query_edit, 2)
        self.version_edit = QLineEdit()
        self.version_edit.setPlaceholderText("游戏版本（可选）")
        search_row.addWidget(self.version_edit, 1)
        search_btn = QPushButton("搜索")
        search_btn.setObjectName("primaryButton")
        search_btn.clicked.connect(self.search)
        search_row.addWidget(search_btn)
        root.addLayout(search_row)

        result_card, result_layout = make_card("在线资源", "来自 Modrinth")
        self.result_scroll = QScrollArea()
        self.result_scroll.setWidgetResizable(True)
        self.result_scroll.setFrameShape(QFrame.NoFrame)
        host = QWidget()
        self.result_layout = QVBoxLayout(host)
        self.result_layout.setContentsMargins(2, 2, 6, 2)
        self.result_layout.setSpacing(8)
        placeholder = QLabel(f"输入关键词搜索{title}，结果会显示在这里")
        placeholder.setObjectName("muted")
        placeholder.setAlignment(Qt.AlignCenter)
        self.result_layout.addWidget(placeholder)
        self.result_layout.addStretch()
        self.result_scroll.setWidget(host)
        result_layout.addWidget(self.result_scroll, 1)
        root.addWidget(result_card, 2)

        installed_card, installed_layout = make_card(
            f"已安装{title}", pack_dir)
        self.list_widget = QListWidget()
        installed_layout.addWidget(self.list_widget, 1)
        buttons = QHBoxLayout()
        toggle = QPushButton("启用 / 禁用")
        toggle.clicked.connect(self.toggle_selected)
        delete = QPushButton("删除")
        delete.setObjectName("dangerButton")
        delete.clicked.connect(self.delete_selected)
        import_btn = QPushButton(f"导入 {extensions[0]}")
        import_btn.clicked.connect(self.import_pack)
        open_btn = QPushButton("打开目录")
        open_btn.setObjectName("linkButton")
        open_btn.clicked.connect(lambda: self.win.open_folder(self.pack_dir))
        buttons.addWidget(toggle)
        buttons.addWidget(delete)
        buttons.addWidget(import_btn)
        buttons.addStretch()
        buttons.addWidget(open_btn)
        installed_layout.addLayout(buttons)
        if hint:
            hint_label = QLabel(hint)
            hint_label.setObjectName("muted")
            hint_label.setWordWrap(True)
            installed_layout.addWidget(hint_label)
        root.addWidget(installed_card, 2)
        self.refresh()

    def search(self):
        query = self.query_edit.text().strip()
        if not query:
            QMessageBox.information(self, "提示", "请输入搜索关键词")
            return
        version = self.version_edit.text().strip()
        clear_layout(self.result_layout)
        self.result_layout.addWidget(QLabel("搜索中..."))
        self.result_layout.addStretch()

        def task(signals):
            hits = core.search_projects(query, self.project_type, version)
            signals.result.emit(hits)

        self.win.run_worker(task, on_result=self._apply_results)

    def _apply_results(self, hits):
        self.current_hits = hits
        clear_layout(self.result_layout)
        self.icon_labels = {}
        if not hits:
            empty = QLabel(f"没有找到匹配的{self.title}")
            empty.setObjectName("muted")
            empty.setAlignment(Qt.AlignCenter)
            self.result_layout.addWidget(empty)
            self.result_layout.addStretch()
            return
        version = self.version_edit.text().strip()
        for project in hits:
            card, icon = make_project_card(
                self.win, project,
                lambda p, v=version: self.win.download_mod(
                    p, v, "", self.extensions))
            self.result_layout.addWidget(card)
            self.icon_labels[project["project_id"]] = icon
        self.result_layout.addStretch()
        load_project_icons(self.win, hits, self.icon_labels)
        self.win.log(f"[+] 找到 {len(hits)} 个{self.title}")

    def refresh(self):
        if not hasattr(self, "list_widget"):
            return
        self.list_widget.clear()
        packs = core.list_packs(self.pack_dir)
        for pack in packs:
            item = QListWidgetItem(("● " if pack["enabled"] else "○ ") + pack["name"])
            item.setData(Qt.UserRole, pack)
            self.list_widget.addItem(item)
        if not packs:
            self.list_widget.addItem(f"还没有安装{self.title}")

    def _selected(self):
        item = self.list_widget.currentItem()
        return item.data(Qt.UserRole) if item and item.data(Qt.UserRole) else None

    def toggle_selected(self):
        pack = self._selected()
        if not pack:
            return
        try:
            core.toggle_pack(self.pack_dir, pack["name"], not pack["enabled"])
            self.win.log(f"[+] 已{'禁用' if pack['enabled'] else '启用'} {pack['name']}")
            self.refresh()
        except Exception as exc:
            self.win.log(f"[✗] 操作失败: {exc}")

    def delete_selected(self):
        pack = self._selected()
        if not pack:
            return
        answer = QMessageBox.question(
            self, "确认删除", f"删除 {pack['name']}？",
            QMessageBox.Yes | QMessageBox.No)
        if answer == QMessageBox.Yes:
            try:
                core.delete_pack(self.pack_dir, pack["name"])
                self.win.log(f"[+] 已删除 {pack['name']}")
                self.refresh()
            except Exception as exc:
                self.win.log(f"[✗] 删除失败: {exc}")

    def import_pack(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, f"导入{self.title}", "",
            f"{self.title} (*{self.extensions[0]});;所有文件 (*)")
        if not files:
            return
        os.makedirs(self.pack_dir, exist_ok=True)
        for path in files:
            try:
                target = os.path.join(self.pack_dir, os.path.basename(path))
                shutil.copy2(path, target)
                self.win.log(f"[+] 已导入 {os.path.basename(path)}")
            except Exception as exc:
                self.win.log(f"[✗] 导入失败 {path}: {exc}")
        self.refresh()


class ExtrasPage(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 22)
        root.setSpacing(12)
        title = QLabel("光影与资源包")
        title.setObjectName("heroTitle")
        root.addWidget(title)

        tabs = QTabWidget()
        self.shader_tab = PackTab(
            win, "光影包", "shader", core.SHADER_DIR,
            hint="提示：需先安装 Iris 或 OptiFine，再把 .zip 光影包放入 shaderpacks 目录。")
        self.resource_tab = PackTab(
            win, "资源包", "resourcepack", core.RESOURCEPACK_DIR,
            hint="提示：资源包支持 .zip 文件与文件夹，禁用后会自动加 .disabled 后缀。")
        tabs.addTab(self.shader_tab, "光影包")
        tabs.addTab(self.resource_tab, "资源包")
        root.addWidget(tabs, 1)

    def refresh(self):
        self.shader_tab.refresh()
        self.resource_tab.refresh()


# ==================== 账户相关对话框 ====================
class AddAccountDialog(QDialog):
    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.setWindowTitle("添加账户")
        self.setMinimumWidth(440)
        layout = QVBoxLayout(self)

        tabs = QTabWidget()
        offline = QWidget()
        offline_layout = QVBoxLayout(offline)
        self.offline_name = QLineEdit()
        self.offline_name.setPlaceholderText("3–16 位字母、数字或下划线")
        offline_layout.addWidget(QLabel("用户名"))
        offline_layout.addWidget(self.offline_name)
        tabs.addTab(offline, "离线账户")

        external = QWidget()
        external_layout = QVBoxLayout(external)
        self.ext_name = QLineEdit()
        self.ext_name.setPlaceholderText("账户用户名")
        self.ext_server = QLineEdit()
        self.ext_server.setPlaceholderText("https://auth.example.com")
        self.ext_password = QLineEdit()
        self.ext_password.setEchoMode(QLineEdit.Password)
        self.ext_password.setPlaceholderText("密码只在本次启动时使用，不会保存")
        external_layout.addWidget(QLabel("用户名"))
        external_layout.addWidget(self.ext_name)
        external_layout.addWidget(QLabel("认证服务器"))
        external_layout.addWidget(self.ext_server)
        external_layout.addWidget(QLabel("密码"))
        external_layout.addWidget(self.ext_password)
        tabs.addTab(external, "外置登录")
        self.tabs = tabs
        layout.addWidget(tabs)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("添加")
        buttons.button(QDialogButtonBox.Cancel).setText("取消")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def accept(self):
        if self.tabs.currentIndex() == 0:
            name = self.offline_name.text().strip()
            if not core.valid_username(name):
                QMessageBox.warning(self, "提示", "用户名需为 3–16 位字母、数字或下划线")
                return
            account = core.make_offline_account(name)
        else:
            name = self.ext_name.text().strip()
            server = self.ext_server.text().strip()
            if not name or not server.startswith("http"):
                QMessageBox.warning(self, "提示", "请填写用户名和有效的认证服务器地址")
                return
            account = core.make_external_account(name, server)
        self.win.add_account(account)
        super().accept()


class MsLoginDialog(QDialog):
    def __init__(self, win, client_id: str, redirect_uri: str):
        super().__init__(win)
        self.win = win
        self.client_id = client_id
        self.redirect_uri = redirect_uri
        self.server = None
        self.setWindowTitle("微软正版登录")
        self.setMinimumWidth(480)

        layout = QVBoxLayout(self)
        self.status = QLabel("正在向微软请求授权...")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        hint = QLabel(
            "请在浏览器中登录微软账户并完成授权。\n"
            "若报告“Invalid app registration”，说明该 Client ID 尚未获得 "
            "Mojang 的 Minecraft API 使用许可，需在设置中更换已获批准的应用 ID。")
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.open_browser = QPushButton("重新打开浏览器")
        self.open_browser.clicked.connect(lambda: self._open_url(self.login_url))
        layout.addWidget(self.open_browser)
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.reject)
        layout.addWidget(self.cancel_btn)
        self.login_url = ""

        def task(signals):
            url, server, verifier = core.ms_login_start(client_id, redirect_uri)
            self.server = server
            signals.result.emit(("url", url))
            code = server.wait(300)
            profile = core.ms_login_complete(client_id, redirect_uri, code, verifier)
            signals.result.emit(("ok", profile))

        self.win.run_worker(
            task,
            on_result=self._on_result,
            on_error=lambda msg: self.status.setText(f"登录失败：{msg}"),
        )

    def reject(self):
        if self.server is not None:
            self.server.event.set()
            self.server.close()
        super().reject()

    def _open_url(self, url: str):
        if url:
            QDesktopServices.openUrl(QUrl(url))

    def _on_result(self, payload):
        kind, value = payload
        if kind == "url":
            self.login_url = value
            self.status.setText("浏览器已打开，请完成授权（等待最多 5 分钟）...")
            self._open_url(value)
        elif kind == "ok":
            self.win.add_account(core.make_microsoft_account(value))
            self.status.setText("登录成功！")
            self.win.log(f"[+] 微软账户登录成功：{value['name']}")
            QMessageBox.information(self, "完成", f"已添加账户 {value['name']}")
            self.accept()


# ==================== 账户页 ====================
class AccountsPage(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 22)
        root.setSpacing(14)

        toolbar = QHBoxLayout()
        title = QLabel("账户管理")
        title.setObjectName("heroTitle")
        toolbar.addWidget(title)
        toolbar.addStretch()
        add_offline = QPushButton("添加离线账户")
        add_offline.clicked.connect(lambda: self._add_dialog(0))
        toolbar.addWidget(add_offline)
        add_external = QPushButton("添加外置账户")
        add_external.clicked.connect(lambda: self._add_dialog(1))
        toolbar.addWidget(add_external)
        add_ms = QPushButton("微软登录")
        add_ms.setObjectName("primaryButton")
        add_ms.clicked.connect(self.add_microsoft)
        toolbar.addWidget(add_ms)
        root.addLayout(toolbar)

        card, layout = make_card("账户列表", "外置登录的密码不会写入配置文件")
        self.list_widget = QListWidget()
        self.list_widget.itemDoubleClicked.connect(self.set_current)
        layout.addWidget(self.list_widget, 1)
        actions = QHBoxLayout()
        use = QPushButton("设为当前账户")
        use.setObjectName("primaryButton")
        use.clicked.connect(self.set_current)
        refresh = QPushButton("刷新令牌")
        refresh.clicked.connect(self.refresh_token)
        delete = QPushButton("删除账户")
        delete.setObjectName("dangerButton")
        delete.clicked.connect(self.remove_account)
        actions.addWidget(use)
        actions.addWidget(refresh)
        actions.addWidget(delete)
        actions.addStretch()
        layout.addLayout(actions)
        hint = QLabel("微软登录需要在设置中填写已获 Mojang 批准的 Azure 应用 Client ID。")
        hint.setObjectName("muted")
        layout.addWidget(hint)
        root.addWidget(card, 1)
        self.refresh()

    def _add_dialog(self, index):
        dialog = AddAccountDialog(self.win)
        dialog.tabs.setCurrentIndex(index)
        dialog.exec()

    def add_microsoft(self):
        client_id = self.win.cfg.get("ms_client_id", "").strip()
        redirect_uri = self.win.cfg.get("ms_redirect_uri", "").strip() or core.DEFAULT_REDIRECT_URI
        if not client_id:
            QMessageBox.information(
                self, "提示",
                "请先在「设置」中填写 Azure 应用 Client ID。\n"
                "该应用必须已获 Mojang 批准使用 Minecraft API。")
            self.win.switch_page(5)
            return
        dialog = MsLoginDialog(self.win, client_id, redirect_uri)
        dialog.exec()

    def refresh(self):
        self.list_widget.clear()
        current = self.win.cfg.get("current_account_id")
        for acc in self.win.cfg.get("accounts", []):
            marker = "★ " if acc["id"] == current else "   "
            item = QListWidgetItem(f"{marker}{core.account_label(acc)}")
            item.setData(Qt.UserRole, acc["id"])
            self.list_widget.addItem(item)

    def _selected(self):
        item = self.list_widget.currentItem()
        if not item:
            return None
        return core.get_account(self.win.cfg, item.data(Qt.UserRole))

    def set_current(self):
        acc = self._selected()
        if not acc:
            return
        self.win.cfg["current_account_id"] = acc["id"]
        self.win.save_cfg()
        self.refresh()
        self.win.pages["launch"].refresh()

    def remove_account(self):
        acc = self._selected()
        if not acc:
            return
        answer = QMessageBox.question(
            self, "确认删除", f"删除账户 {core.account_label(acc)}？",
            QMessageBox.Yes | QMessageBox.No)
        if answer != QMessageBox.Yes:
            return
        self.win.cfg["accounts"] = [
            a for a in self.win.cfg["accounts"] if a["id"] != acc["id"]]
        if self.win.cfg.get("current_account_id") == acc["id"]:
            self.win.cfg["current_account_id"] = (
                self.win.cfg["accounts"][0]["id"] if self.win.cfg["accounts"] else "")
        self.win.save_cfg()
        self.refresh()
        self.win.pages["launch"].refresh()

    def refresh_token(self):
        acc = self._selected()
        if not acc or acc["type"] != "microsoft":
            QMessageBox.information(self, "提示", "只有微软账户需要刷新令牌")
            return
        client_id = self.win.cfg.get("ms_client_id", "").strip()
        redirect_uri = self.win.cfg.get("ms_redirect_uri", "").strip() or core.DEFAULT_REDIRECT_URI
        if not client_id or not acc.get("refresh_token"):
            QMessageBox.information(self, "提示", "该账户缺少刷新令牌，请重新登录")
            return

        def task(signals):
            profile = core.ms_refresh(acc, client_id, redirect_uri)
            signals.result.emit(profile)

        def on_result(profile):
            acc.update({
                "username": profile["name"], "uuid": profile["id"],
                "token": profile["access_token"],
                "refresh_token": profile.get("refresh_token", acc["refresh_token"]),
                "saved_at": time.time(),
            })
            self.win.save_cfg()
            self.win.log(f"[+] 已刷新微软账户 {acc['username']} 的令牌")
            self.refresh()

        self.win.run_worker(task, on_result=on_result)


# ==================== 设置页 ====================
class SettingsPage(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 22)
        root.setSpacing(14)

        title = QLabel("设置")
        title.setObjectName("heroTitle")
        root.addWidget(title)

        general, general_layout = make_card("常规")
        theme_row = QHBoxLayout()
        theme_row.addWidget(QLabel("界面主题"))
        self.theme_combo = QComboBox()
        self.theme_combo.addItem("浅色", "light")
        self.theme_combo.addItem("深色", "dark")
        self.theme_combo.setCurrentIndex(
            0 if win.cfg.get("theme", "light") == "light" else 1)
        self.theme_combo.currentIndexChanged.connect(self._change_theme)
        theme_row.addWidget(self.theme_combo, 1)
        general_layout.addLayout(theme_row)

        mem_row = QHBoxLayout()
        mem_row.addWidget(QLabel("默认内存"))
        self.memory_combo = QComboBox()
        for label, value in memory_options():
            self.memory_combo.addItem(label, value)
        set_combo_memory(self.memory_combo, int(win.cfg.get("memory_mb", 4096)))
        self.memory_combo.currentIndexChanged.connect(self._change_memory)
        mem_row.addWidget(self.memory_combo, 1)
        general_layout.addLayout(mem_row)

        java_row = QHBoxLayout()
        java_row.addWidget(QLabel("Java 路径"))
        self.java_edit = QLineEdit(win.cfg.get("java_path", ""))
        self.java_edit.setPlaceholderText("留空自动查找")
        self.java_edit.editingFinished.connect(self._change_java)
        java_row.addWidget(self.java_edit, 1)
        general_layout.addLayout(java_row)
        root.addWidget(general)

        ms_card, ms_layout = make_card("微软登录", "需要使用已获 Mojang 批准的 Azure 应用")
        id_row = QHBoxLayout()
        id_row.addWidget(QLabel("Client ID"))
        self.client_id_edit = QLineEdit(win.cfg.get("ms_client_id", ""))
        self.client_id_edit.setPlaceholderText("复制自 Azure 应用注册页")
        self.client_id_edit.editingFinished.connect(self._save_ms)
        id_row.addWidget(self.client_id_edit, 1)
        ms_layout.addLayout(id_row)

        redirect_row = QHBoxLayout()
        redirect_row.addWidget(QLabel("回调地址"))
        self.redirect_edit = QLineEdit(
            win.cfg.get("ms_redirect_uri", core.DEFAULT_REDIRECT_URI))
        self.redirect_edit.editingFinished.connect(self._save_ms)
        redirect_row.addWidget(self.redirect_edit, 1)
        ms_layout.addLayout(redirect_row)

        note = QLabel(
            "Azure 应用需启用“公共客户端流”，并添加上述回调地址作为 Web 重定向 URI。\n"
            "新建应用还需通过 Mojang 的 AppID 登记表单申请 Minecraft API 许可。")
        note.setObjectName("muted")
        note.setWordWrap(True)
        ms_layout.addWidget(note)

        guide = QPushButton("打开 Mojang 申请说明")
        guide.setObjectName("linkButton")
        guide.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(
            "https://help.minecraft.net/hc/en-us/articles/16254801392141")))
        ms_layout.addWidget(guide)
        root.addWidget(ms_card)

        data_card, data_layout = make_card("数据目录")
        path = QLabel(core.APP_DIR)
        path.setWordWrap(True)
        data_layout.addWidget(path)
        buttons = QHBoxLayout()
        open_app = QPushButton("打开程序目录")
        open_app.clicked.connect(lambda: self.win.open_folder(core.APP_DIR))
        open_game = QPushButton("打开游戏目录")
        open_game.clicked.connect(lambda: self.win.open_folder(core.MC_DIR))
        buttons.addWidget(open_app)
        buttons.addWidget(open_game)
        buttons.addStretch()
        data_layout.addLayout(buttons)
        about = QLabel(f"{APP_TITLE} v{APP_VERSION} · 基于 minecraft-launcher-lib")
        about.setObjectName("muted")
        data_layout.addWidget(about)
        root.addWidget(data_card)
        root.addStretch()

    def _change_theme(self):
        self.win.cfg["theme"] = self.theme_combo.currentData()
        self.win.save_cfg()
        self.win.apply_theme()

    def _change_memory(self):
        self.win.cfg["memory_mb"] = int(self.memory_combo.currentData() or 4096)
        self.win.save_cfg()
        self.win.pages["launch"].refresh()

    def _change_java(self):
        self.win.cfg["java_path"] = self.java_edit.text().strip()
        self.win.save_cfg()
        self.win.pages["launch"].refresh()

    def _save_ms(self):
        self.win.cfg["ms_client_id"] = self.client_id_edit.text().strip()
        self.win.cfg["ms_redirect_uri"] = (
            self.redirect_edit.text().strip() or core.DEFAULT_REDIRECT_URI)
        self.win.save_cfg()


# ==================== 日志页 ====================
class LogsPage(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 22)
        root.setSpacing(12)
        title = QLabel("运行日志")
        title.setObjectName("heroTitle")
        root.addWidget(title)
        self.view = QPlainTextEdit()
        self.view.setObjectName("logView")
        self.view.setReadOnly(True)
        self.view.setMaximumBlockCount(5000)
        root.addWidget(self.view, 1)
        buttons = QHBoxLayout()
        clear = QPushButton("清空显示")
        clear.clicked.connect(self.view.clear)
        copy = QPushButton("复制全部")
        copy.clicked.connect(lambda: QApplication.clipboard().setText(self.view.toPlainText()))
        open_logs = QPushButton("打开日志目录")
        open_logs.clicked.connect(lambda: self.win.open_folder(os.path.join(core.APP_DIR, "logs")))
        buttons.addWidget(clear)
        buttons.addWidget(copy)
        buttons.addWidget(open_logs)
        buttons.addStretch()
        root.addLayout(buttons)

    def append(self, message: str):
        self.view.appendPlainText(message)
        cursor = self.view.textCursor()
        cursor.movePosition(QTextCursor.End)
        self.view.setTextCursor(cursor)


# ==================== 主窗口 ====================
class LauncherWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.cfg = core.load_config()
        self.threadpool = QThreadPool()
        self.threadpool.setMaxThreadCount(4)
        self.pages: dict[str, QWidget] = {}
        self.launching = False
        self.setWindowTitle(APP_TITLE)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
        self.resize(1080, 760)
        self.setMinimumSize(940, 660)

        self._build_ui()
        self.apply_theme()
        self.log(f"[{time.strftime('%H:%M:%S')}] {APP_TITLE} v{APP_VERSION} 已就绪")
        self.log(f"游戏目录：{core.MC_DIR}")

    def _build_ui(self):
        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.titlebar = TitleBar(self)
        self.titlebar.build()
        root.addWidget(self.titlebar)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        root.addLayout(body, 1)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(190)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(14, 18, 14, 14)
        side_layout.setSpacing(5)
        brand = QLabel("MC-Launcher")
        brand.setObjectName("sideBrand")
        side_layout.addWidget(brand)
        sub = QLabel("MINECRAFT LAUNCHER")
        sub.setObjectName("sideSub")
        side_layout.addWidget(sub)
        side_layout.addSpacing(18)

        nav_items = [
            ("▶", "启动游戏"), ("▦", "版本选择"), ("⬡", "Mod 管理"),
            ("✧", "光影资源"), ("☺", "账户管理"), ("⚙", "设置"),
            ("≡", "运行日志"),
        ]
        self.nav_buttons = []
        for index, (icon, text) in enumerate(nav_items):
            btn = QPushButton(f"  {icon}    {text}")
            btn.setObjectName("navButton")
            btn.setCheckable(True)
            btn.clicked.connect(lambda _checked, i=index: self.switch_page(i))
            side_layout.addWidget(btn)
            self.nav_buttons.append(btn)
        side_layout.addStretch()
        footer = QLabel(f"v{APP_VERSION}\n便携版 · 数据跟随程序目录")
        footer.setObjectName("sideFooter")
        side_layout.addWidget(footer)
        body.addWidget(sidebar)

        self.stack = QStackedWidget()
        body.addWidget(self.stack, 1)

        self.pages = {
            "launch": LaunchPage(self),
            "versions": VersionsPage(self),
            "mods": ModsPage(self),
            "extras": ExtrasPage(self),
            "accounts": AccountsPage(self),
            "settings": SettingsPage(self),
            "logs": LogsPage(self),
        }
        for page in self.pages.values():
            self.stack.addWidget(page)
        self.nav_buttons[0].setChecked(True)
        self.stack.setCurrentIndex(0)
        self.pages["launch"].refresh()

    def switch_page(self, index: int):
        self.stack.setCurrentIndex(index)
        for i, btn in enumerate(self.nav_buttons):
            btn.setChecked(i == index)

    def apply_theme(self):
        theme = self.cfg.get("theme", "light")
        QApplication.instance().setStyleSheet(build_qss(theme))

    def toggle_theme(self):
        self.cfg["theme"] = "dark" if self.cfg.get("theme") != "dark" else "light"
        self.save_cfg()
        self.apply_theme()
        page = self.pages["settings"]
        if page.theme_combo.currentData() != self.cfg["theme"]:
            page.theme_combo.setCurrentIndex(0 if self.cfg["theme"] == "light" else 1)
        self.log(f"[*] 已切换至{'深色' if self.cfg['theme'] == 'dark' else '浅色'}主题")

    def toggle_maximize(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def save_cfg(self):
        core.save_config(self.cfg)

    def log(self, message: str):
        logs_page = getattr(self, "pages", {}).get("logs")
        if logs_page is not None:
            logs_page.append(message)
        try:
            logs_dir = os.path.join(core.APP_DIR, "logs")
            os.makedirs(logs_dir, exist_ok=True)
            path = os.path.join(logs_dir, "launcher-" + time.strftime("%Y-%m-%d") + ".log")
            with open(path, "a", encoding="utf-8") as f:
                f.write(message + "\n")
        except Exception:
            pass

    def on_progress(self, current: int, maximum: int):
        launch_page = getattr(self, "pages", {}).get("launch")
        if launch_page is None:
            return
        progress = launch_page.progress
        if maximum > 0:
            progress.setMaximum(maximum)
        if current >= 0:
            progress.setValue(current)

    def run_worker(self, fn, on_result=None, on_error=None, on_finished=None):
        worker = Worker(fn)
        worker.signals.log.connect(self.log)
        worker.signals.progress.connect(self.on_progress)
        if on_result:
            worker.signals.result.connect(on_result)
        worker.signals.error.connect(
            on_error or (lambda msg: self.log(f"[✗] {msg}")))
        if on_finished:
            worker.signals.finished.connect(on_finished)
        self.threadpool.start(worker)
        return worker

    def open_folder(self, path: str):
        if not os.path.isdir(path):
            os.makedirs(path, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def add_account(self, account: dict):
        self.cfg["accounts"].append(account)
        self.cfg["current_account_id"] = account["id"]
        self.save_cfg()
        self.pages["accounts"].refresh()
        self.pages["launch"].refresh()
        self.log(f"[+] 已添加账户 {core.account_label(account)}")

    def install_version(self, version: str, loader: str):
        self.log(f"[*] 开始安装 {version}（{core.LOADER_NAMES.get(loader, '原版')}）")

        def task(signals):
            callback = {
                "setStatus": lambda s: signals.log.emit(f"[安装] {s}"),
                "setProgress": lambda p: signals.progress.emit(p, -1),
                "setMax": lambda m: signals.progress.emit(-1, max(m, 1)),
            }
            java = self.cfg.get("java_path", "").strip() or None
            installed_id = core.install_version(version, loader, callback, java)
            signals.result.emit(installed_id)

        def on_result(installed_id):
            self.log(f"[+] 安装完成：{installed_id}")
            self.cfg["selected_version"] = installed_id
            self.cfg["selected_loader"] = loader
            self.save_cfg()
            self.pages["versions"].refresh_installed()
            self.pages["launch"].refresh()

        self.run_worker(task, on_result=on_result,
                        on_finished=lambda: self.on_progress(0, 100))

    def download_mod(self, mod: dict, version: str, loader: str,
                     extensions: tuple[str, ...] = (".jar",)):
        self.log(f"[*] 准备下载 {mod.get('title')}")

        def task(signals):
            url, filename = core.get_download_info(
                mod["project_id"], version, loader, extensions)
            signals.log.emit(f"[*] 正在下载 {filename}")
            core.download_mod(url, filename, core.MODS_DIR,
                              lambda done, total: signals.progress.emit(done, total))
            signals.result.emit(filename)

        def on_result(filename):
            self.log(f"[+] 已下载 {filename}")
            self.pages["mods"].refresh_installed()
            self.pages["launch"].refresh()
            if "extras" in self.pages:
                self.pages["extras"].refresh()

        self.run_worker(task, on_result=on_result,
                        on_finished=lambda: self.on_progress(0, 100))

    def launch_game(self, version: str, loader: str):
        if self.launching:
            QMessageBox.information(self, "提示", "游戏正在启动中，请稍候")
            return
        account = core.current_account(self.cfg)
        if not account:
            QMessageBox.warning(self, "提示", "请先在「账户管理」添加一个账户")
            self.switch_page(4)
            return

        password = ""
        if account["type"] == "external":
            password, ok = QInputDialog.getText(
                self, "外置登录", f"请输入 {account['username']} 的密码：",
                QLineEdit.Password)
            if not ok:
                return
            if not password:
                QMessageBox.warning(self, "提示", "请输入密码")
                return
            if not os.path.isfile(core.AUTHLIB_JAR):
                QMessageBox.warning(
                    self, "提示",
                    f"未找到 {core.AUTHLIB_JAR_NAME}，请放在程序目录：\n{core.APP_DIR}")
                return

        client_id = self.cfg.get("ms_client_id", "").strip()
        if (account["type"] == "microsoft" and core.account_needs_refresh(account)
                and not client_id):
            QMessageBox.warning(self, "提示", "微软账户需要刷新令牌，请先在设置中填写 Client ID")
            self.switch_page(5)
            return

        memory_mb = int(self.cfg.get("memory_mb", 4096))
        java_path = self.cfg.get("java_path", "").strip()
        self.launching = True
        self.pages["launch"].launch_btn.setEnabled(False)
        self.pages["launch"].launch_btn.setText("启动中...")
        self.pages["launch"].status.setText("正在准备游戏...")

        def task(signals):
            current = dict(account)
            if current["type"] == "microsoft" and core.account_needs_refresh(current):
                signals.log.emit("[*] 刷新微软账户令牌...")
                profile = core.ms_refresh(
                    current, client_id,
                    self.cfg.get("ms_redirect_uri") or core.DEFAULT_REDIRECT_URI)
                current.update({
                    "username": profile["name"], "uuid": profile["id"],
                    "token": profile["access_token"],
                    "refresh_token": profile.get("refresh_token", current["refresh_token"]),
                    "saved_at": time.time(),
                })
                signals.result.emit(("account", current))

            callback = {
                "setStatus": lambda s: signals.log.emit(f"[安装] {s}"),
                "setProgress": lambda p: signals.progress.emit(p, -1),
                "setMax": lambda m: signals.progress.emit(-1, max(m, 1)),
            }
            signals.log.emit(f"[*] 检查版本 {version} ...")
            installed_id = core.install_version(version, loader, callback, java_path or None)
            options = core.build_launch_options(current, memory_mb, java_path, password)
            command = mll.command.get_minecraft_command(installed_id, core.MC_DIR, options)
            signals.log.emit("[*] 正在拉起游戏进程 ...")
            subprocess.Popen(command, cwd=core.MC_DIR)
            signals.result.emit(("launched", installed_id))

        def on_result(payload):
            kind, value = payload
            if kind == "account":
                for i, acc in enumerate(self.cfg["accounts"]):
                    if acc["id"] == value["id"]:
                        self.cfg["accounts"][i] = value
                self.save_cfg()
                self.pages["accounts"].refresh()
            elif kind == "launched":
                self.log(f"[+] 游戏已启动：{value}（可关闭启动器）")
                self.pages["launch"].status.setText(f"已启动 {value}")

        def on_finished():
            self.launching = False
            btn = self.pages["launch"].launch_btn
            btn.setEnabled(True)
            btn.setText("启动游戏")
            self.on_progress(0, 100)

        self.run_worker(task, on_result=on_result, on_finished=on_finished)

    def closeEvent(self, event):
        self.threadpool.waitForDone(1500)
        event.accept()


def install_excepthook():
    def hook(exc_type, exc_value, exc_tb):
        text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        try:
            logs_dir = os.path.join(core.APP_DIR, "logs")
            os.makedirs(logs_dir, exist_ok=True)
            with open(os.path.join(logs_dir, "crash.log"), "a", encoding="utf-8") as f:
                f.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} =====\n{text}")
        except Exception:
            pass
        sys.__excepthook__(exc_type, exc_value, exc_tb)

    sys.excepthook = hook


def main():
    install_excepthook()
    app = QApplication(sys.argv)
    app.setFont(QFont("Microsoft YaHei UI", 10))
    window = LauncherWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
