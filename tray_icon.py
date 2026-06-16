# -*- coding: utf-8 -*-
"""系统托盘图标模块"""

import sys
import os
from PyQt5.QtWidgets import QSystemTrayIcon, QMenu, QAction, QApplication
from PyQt5.QtGui import QIcon, QPixmap, QPainter, QColor, QBrush
from PyQt5.QtCore import Qt, QCoreApplication


class TrayIcon(QSystemTrayIcon):
    def __init__(self, parent_window, config):
        super().__init__(parent_window)
        self.parent = parent_window
        self.config = config
        self.setIcon(self._create_icon())
        self.setToolTip("网络流量监控 v3.3")
        self.activated.connect(self._on_activated)
        self._setup_menu()

    def _create_icon(self):
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setBrush(QBrush(QColor(94, 129, 172)))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(8, 8, 48, 48)
        painter.setBrush(QBrush(QColor(255, 255, 255)))
        painter.drawRect(20, 12, 4, 18)
        painter.drawRect(40, 12, 4, 18)
        painter.drawRect(12, 20, 18, 4)
        painter.drawRect(34, 20, 18, 4)
        painter.end()
        return QIcon(pixmap)

    def _setup_menu(self):
        menu = QMenu()
        show_action = QAction("📂 显示窗口", self)
        show_action.triggered.connect(self._show_window)
        menu.addAction(show_action)

        hide_action = QAction("🔽 隐藏窗口", self)
        hide_action.triggered.connect(self._hide_window)
        menu.addAction(hide_action)

        menu.addSeparator()

        self.auto_start_action = QAction(
            "✅ 开机自启动" if self.config.get('auto_start', False) else "⬜ 开机自启动",
            self
        )
        self.auto_start_action.triggered.connect(self._toggle_auto_start)
        menu.addAction(self.auto_start_action)

        menu.addSeparator()

        exit_action = QAction("🚪 退出程序", self)
        exit_action.triggered.connect(self._exit_app)
        menu.addAction(exit_action)

        self.setContextMenu(menu)

    def _show_window(self):
        self.parent.showNormal()
        self.parent.raise_()
        self.parent.activateWindow()

    def _hide_window(self):
        self.parent.hide()

    def _on_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            if self.parent.isVisible():
                self.parent.hide()
            else:
                self._show_window()

    def _toggle_auto_start(self):
        new_state = not self.config.get('auto_start', False)
        self.config['auto_start'] = new_state
        self._set_auto_start(new_state)
        # 修复6：持久化配置
        self.parent._save_config()
        # 修复5：使用保存的 action 引用，避免索引错误
        self.auto_start_action.setText("✅ 开机自启动" if new_state else "⬜ 开机自启动")

    def _set_auto_start(self, enable):
        if sys.platform == 'win32':
            import winreg
            key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
            try:
                key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE)
                if enable:
                    exe_path = sys.executable if getattr(sys, 'frozen', False) else sys.argv[0]
                    winreg.SetValueEx(key, "TrafficMonitor", 0, winreg.REG_SZ, f'"{exe_path}"')
                else:
                    try:
                        winreg.DeleteValue(key, "TrafficMonitor")
                    except FileNotFoundError:
                        pass
                winreg.CloseKey(key)
            except Exception as e:
                self.parent.status_bar.showMessage(f"自启动设置失败: {e}")

    def _exit_app(self):
        QCoreApplication.quit()

    def update_menu_auto_start(self):
        # 修复5：使用 action 引用
        self.auto_start_action.setText(
            "✅ 开机自启动" if self.config.get('auto_start', False) else "⬜ 开机自启动"
        )