#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
网络流量监控 v3.3 - 世界级最终版（所有错误已修复）
"""

import sys
import os
import platform
import time
import json
from collections import deque
from datetime import datetime, timedelta

from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QPushButton, QComboBox, QLabel,
                             QSlider, QTableWidget, QTableWidgetItem, QGroupBox,
                             QStatusBar, QMessageBox, QTabWidget, QFileDialog,
                             QSystemTrayIcon)                # ← 修复2：导入 QSystemTrayIcon
from PyQt5.QtCore import Qt, QDateTime, QTimer, QCoreApplication
from PyQt5.QtChart import (QChart, QChartView, QPieSeries, QPieSlice,
                           QLineSeries, QValueAxis, QDateTimeAxis)
from PyQt5.QtGui import QFont, QColor, QPalette, QPainter, QLinearGradient, QBrush, QPen

from monitor_core import MonitorWorker, get_interface_list
from report import export_csv, export_html
from tray_icon import TrayIcon

# ---------- 启动日志 ----------
def write_log(msg):
    try:
        log_path = os.path.join(os.path.dirname(sys.argv[0]), 'startup.log')
        with open(log_path, 'a', encoding='utf-8') as f:
            f.write(f"{datetime.now().strftime('%H:%M:%S.%f')} - {msg}\n")
    except:
        pass

write_log("===== 程序启动 =====")

# ---------- 样式 ----------
STYLE_SHEET = """
QMainWindow { background-color: #1e1e2e; }
QGroupBox { color: #cdd6f4; font-weight: bold; border: 1px solid #313244; border-radius: 10px; margin-top: 1.5ex; background-color: #1e1e2e; }
QGroupBox::title { subcontrol-origin: margin; left: 15px; padding: 0 8px 0 8px; background-color: #1e1e2e; }
QLabel { color: #cdd6f4; font-family: "Segoe UI", "Microsoft YaHei", sans-serif; }
QPushButton { background-color: #45475a; color: #cdd6f4; border: none; padding: 8px 16px; border-radius: 8px; font-weight: bold; font-family: "Segoe UI", "Microsoft YaHei", sans-serif; }
QPushButton:hover { background-color: #585b70; }
QPushButton:pressed { background-color: #313244; }
QPushButton:disabled { background-color: #313244; color: #6c7086; }
QComboBox, QSlider { background-color: #313244; color: #cdd6f4; border: 1px solid #45475a; border-radius: 6px; padding: 4px; font-family: "Segoe UI", "Microsoft YaHei", sans-serif; }
QComboBox::drop-down { border: none; }
QTableWidget { background-color: #1e1e2e; color: #cdd6f4; gridline-color: #313244; font-family: "Segoe UI", "Microsoft YaHei", sans-serif; }
QHeaderView::section { background-color: #313244; color: #cdd6f4; padding: 6px; border: none; }
QTabWidget::pane { background: #1e1e2e; border: 1px solid #313244; border-radius: 8px; }
QTabBar::tab { background: #313244; color: #a6adc8; padding: 8px 16px; border-top-left-radius: 6px; border-top-right-radius: 6px; font-family: "Segoe UI", "Microsoft YaHei", sans-serif; }
QTabBar::tab:selected { background: #45475a; color: #cdd6f4; }
QStatusBar { color: #a6adc8; background-color: #1e1e2e; font-family: "Segoe UI", "Microsoft YaHei", sans-serif; }
"""

# ---------- 启动动画 ----------
class SplashScreen(QWidget):
    def __init__(self):
        write_log("SplashScreen __init__ 开始")
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.SplashScreen)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(400, 260)
        self.angle = 0
        self.timer = QTimer()
        self.timer.timeout.connect(self._rotate)
        self.timer.start(30)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        title = QLabel("🚀 网络流量监控")
        title.setFont(QFont("Segoe UI", 18, QFont.Bold))
        title.setStyleSheet("color: #cdd6f4;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        sub = QLabel("正在加载，请稍候...")
        sub.setFont(QFont("Segoe UI", 10))
        sub.setStyleSheet("color: #a6adc8;")
        sub.setAlignment(Qt.AlignCenter)
        layout.addWidget(sub)
        self.status_label = QLabel("初始化...")
        self.status_label.setFont(QFont("Segoe UI", 9))
        self.status_label.setStyleSheet("color: #89b4fa;")
        self.status_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.status_label)
        self.canvas = QWidget()
        self.canvas.setFixedSize(80, 80)
        self.canvas.paintEvent = self._draw_ring
        layout.addWidget(self.canvas, alignment=Qt.AlignCenter)
        footer = QLabel("v3.3 · 企业版")
        footer.setFont(QFont("Segoe UI", 8))
        footer.setStyleSheet("color: #6c7086;")
        footer.setAlignment(Qt.AlignCenter)
        layout.addWidget(footer)
        self.center()
        write_log("SplashScreen __init__ 完成")

    def _rotate(self):
        self.angle = (self.angle + 6) % 360
        self.canvas.update()

    def _draw_ring(self, event):
        painter = QPainter(self.canvas)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = self.canvas.rect().adjusted(5, 5, -5, -5)
        pen = QPen()
        pen.setWidth(6)
        pen.setCapStyle(Qt.RoundCap)
        gradient = QLinearGradient(0, 0, 80, 80)
        gradient.setColorAt(0, QColor(94, 129, 172))
        gradient.setColorAt(0.5, QColor(234, 67, 53))
        gradient.setColorAt(1.0, QColor(251, 188, 5))
        pen.setBrush(gradient)
        painter.setPen(pen)
        painter.drawArc(rect, -90 * 16, self.angle * 16)

    def set_status(self, text):
        self.status_label.setText(text)
        QApplication.processEvents()

    def center(self):
        screen = QApplication.primaryScreen().geometry()
        self.move(screen.center() - self.rect().center())

# ---------- 权限 ----------
def is_admin():
    if platform.system() == 'Windows':
        try:
            import ctypes
            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        except (ImportError, AttributeError):
            return False
    else:
        return os.geteuid() == 0

def relaunch_as_admin():
    if platform.system() != 'Windows':
        return False
    try:
        import ctypes
        ctypes.windll.shell32.ShellExecuteW(
            None, "runas", sys.executable, " ".join(sys.argv), None, 1
        )
        return True
    except Exception:
        return False

# ---------- 主窗口 ----------
class MainWindow(QMainWindow):
    def __init__(self):
        write_log("MainWindow __init__ 开始")
        super().__init__()
        self.worker = None
        self.trend_data = deque(maxlen=60)
        self.latest_stats = {}
        write_log("开始加载配置...")
        self.config = self._load_config()
        write_log("配置加载完成")
        write_log("开始设置UI...")
        self._setup_ui()
        write_log("UI设置完成")
        write_log("开始加载网卡列表...")
        self._load_interfaces()
        write_log("网卡列表加载完成")

        try:
            write_log("准备更新按钮状态...")
            self._update_button_state()
            write_log("按钮状态更新完成")
        except Exception as e:
            write_log(f"更新按钮状态异常: {e}")
            import traceback
            write_log(traceback.format_exc())
            raise

        try:
            write_log("准备创建托盘图标...")
            self.tray = TrayIcon(self, self.config)
            self.tray.show()
            write_log("托盘图标创建完成")
        except Exception as e:
            write_log(f"创建托盘图标异常: {e}")
            import traceback
            write_log(traceback.format_exc())
            raise

        try:
            write_log("设置自动导出...")
            self._setup_auto_export()
            write_log("自动导出设置完成")
        except Exception as e:
            write_log(f"设置自动导出异常: {e}")
            import traceback
            write_log(traceback.format_exc())
            raise

        write_log("MainWindow __init__ 完成")

    def _load_config(self):
        config_path = os.path.join(os.path.dirname(sys.argv[0]), 'config.json')
        default = {
            'auto_start': False,
            'auto_export_enabled': False,
            'auto_export_interval': 3600,
            'auto_export_path': os.path.expanduser("~/Documents/流量报表"),
            'close_to_tray': True
        }
        if os.path.exists(config_path):
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    cfg = json.load(f)
                    for k, v in default.items():
                        if k not in cfg:
                            cfg[k] = v
                    return cfg
            except:
                return default
        return default

    def _save_config(self):
        config_path = os.path.join(os.path.dirname(sys.argv[0]), 'config.json')
        try:
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"保存配置失败: {e}")

    def _setup_ui(self):
        write_log("_setup_ui 开始")
        self.setWindowTitle("网络流量监控 v3.3")
        self.setMinimumSize(1100, 800)
        self.setStyleSheet(STYLE_SHEET)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setSpacing(12)
        main_layout.setContentsMargins(15, 15, 15, 15)

        control_bar = QHBoxLayout()
        control_bar.setSpacing(10)
        self.interface_combo = QComboBox()
        self.interface_combo.setMinimumWidth(220)
        self.start_btn = QPushButton("▶ 开始抓包")
        self.start_btn.clicked.connect(self._start_capture)
        self.stop_btn = QPushButton("■ 停止")
        self.stop_btn.clicked.connect(self._stop_capture)
        self.stop_btn.setEnabled(False)
        self.pause_btn = QPushButton("⏸ 暂停")
        self.pause_btn.clicked.connect(self._toggle_pause)
        self.pause_btn.setEnabled(False)
        self.clear_btn = QPushButton("🗑 清空统计")
        self.clear_btn.clicked.connect(self._clear_stats)
        self.clear_btn.setEnabled(False)
        self.export_btn = QPushButton("📤 导出报表")
        self.export_btn.clicked.connect(self._export_report)
        self.export_btn.setEnabled(False)

        interval_layout = QHBoxLayout()
        interval_layout.addWidget(QLabel("刷新间隔:"))
        self.interval_slider = QSlider(Qt.Horizontal)
        self.interval_slider.setRange(2, 20)
        self.interval_slider.setValue(10)
        self.interval_slider.valueChanged.connect(self._interval_changed)
        self.interval_label = QLabel("1.0 秒")
        interval_layout.addWidget(self.interval_slider)
        interval_layout.addWidget(self.interval_label)

        self.promiscuous_btn = QPushButton("🔒 普通模式")
        self.promiscuous_btn.setCheckable(True)
        self.promiscuous_btn.setStyleSheet("background-color: #45475a;")
        self.promiscuous_btn.toggled.connect(self._toggle_promiscuous)

        control_bar.addWidget(QLabel("接口:"))
        control_bar.addWidget(self.interface_combo)
        control_bar.addWidget(self.start_btn)
        control_bar.addWidget(self.stop_btn)
        control_bar.addWidget(self.pause_btn)
        control_bar.addWidget(self.clear_btn)
        control_bar.addWidget(self.export_btn)
        control_bar.addLayout(interval_layout)
        control_bar.addWidget(self.promiscuous_btn)
        control_bar.addStretch()
        main_layout.addLayout(control_bar)

        stats_group = QGroupBox("实时统计")
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(15)
        self.total_packets_label = QLabel("数据包: 0")
        self.total_bytes_label = QLabel("字节: 0")
        self.rate_pkts_label = QLabel("包速率: 0.0 pkt/s")
        self.rate_bytes_label = QLabel("字节速率: 0.0 B/s")
        self.elapsed_label = QLabel("已运行: 0 秒")
        for lbl in (self.total_packets_label, self.total_bytes_label,
                    self.rate_pkts_label, self.rate_bytes_label, self.elapsed_label):
            lbl.setFont(QFont("Segoe UI", 10, QFont.Bold))
            lbl.setStyleSheet("padding: 8px 14px; background-color: #313244; border-radius: 8px;")
        stats_layout.addWidget(self.total_packets_label)
        stats_layout.addWidget(self.total_bytes_label)
        stats_layout.addWidget(self.rate_pkts_label)
        stats_layout.addWidget(self.rate_bytes_label)
        stats_layout.addWidget(self.elapsed_label)
        stats_layout.addStretch()
        stats_group.setLayout(stats_layout)
        main_layout.addWidget(stats_group)

        tab_widget = QTabWidget()
        tab_widget.setStyleSheet("QTabWidget::pane { background: #1e1e2e; border: 1px solid #313244; border-radius: 8px; }")
        chart_tab = QWidget()
        chart_layout = QVBoxLayout(chart_tab)
        chart_layout.setSpacing(10)
        self.chart_view = QChartView()
        self.chart_view.setMinimumHeight(220)
        self.chart_view.setRenderHint(QPainter.Antialiasing)
        chart_layout.addWidget(self.chart_view)
        self.trend_view = QChartView()
        self.trend_view.setMinimumHeight(220)
        self.trend_view.setRenderHint(QPainter.Antialiasing)
        self._init_trend_chart()
        chart_layout.addWidget(self.trend_view)
        tab_widget.addTab(chart_tab, "📊 图表")

        table_tab = QWidget()
        table_layout = QVBoxLayout(table_tab)
        self.proto_table = QTableWidget(0, 3)
        self.proto_table.setHorizontalHeaderLabels(["协议", "包数", "字节数"])
        self.proto_table.horizontalHeader().setStretchLastSection(True)
        self.proto_table.setEditTriggers(QTableWidget.NoEditTriggers)
        table_layout.addWidget(self.proto_table)
        tab_widget.addTab(table_tab, "📋 详情")

        main_layout.addWidget(tab_widget, 1)

        # 修复7：避免与父类方法同名
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪，请选择接口并点击“开始抓包”")
        self._update_chart({})
        write_log("_setup_ui 完成")

    def _init_trend_chart(self):
        write_log("_init_trend_chart 开始")
        self.trend_series_pkts = QLineSeries()
        self.trend_series_pkts.setName("包/秒")
        self.trend_series_pkts.setColor(QColor(94, 129, 172))
        self.trend_series_bytes = QLineSeries()
        self.trend_series_bytes.setName("KB/秒")
        self.trend_series_bytes.setColor(QColor(234, 67, 53))

        self.trend_chart = QChart()
        self.trend_chart.addSeries(self.trend_series_pkts)
        self.trend_chart.addSeries(self.trend_series_bytes)
        self.trend_chart.setTitle("流量速率趋势 (最近 60 秒)")
        self.trend_chart.setAnimationOptions(QChart.SeriesAnimations)
        self.trend_chart.setTheme(QChart.ChartThemeDark)

        axisX = QDateTimeAxis()
        axisX.setFormat("hh:mm:ss")
        axisX.setTitleText("时间")
        self.trend_chart.addAxis(axisX, Qt.AlignBottom)
        self.trend_series_pkts.attachAxis(axisX)
        self.trend_series_bytes.attachAxis(axisX)

        axisY_pkts = QValueAxis()
        axisY_pkts.setLabelFormat("%.1f")
        axisY_pkts.setTitleText("包/秒")
        self.trend_chart.addAxis(axisY_pkts, Qt.AlignLeft)
        self.trend_series_pkts.attachAxis(axisY_pkts)

        axisY_bytes = QValueAxis()
        axisY_bytes.setLabelFormat("%.1f")
        axisY_bytes.setTitleText("KB/秒")
        self.trend_chart.addAxis(axisY_bytes, Qt.AlignRight)
        self.trend_series_bytes.attachAxis(axisY_bytes)

        self.trend_chart.legend().setVisible(True)
        self.trend_chart.legend().setAlignment(Qt.AlignTop)
        self.trend_view.setChart(self.trend_chart)
        write_log("_init_trend_chart 完成")

    def _load_interfaces(self):
        write_log("_load_interfaces 开始")
        try:
            ifaces = get_interface_list()
            write_log(f"get_interface_list 返回 {len(ifaces)} 个接口")
            self.interface_combo.clear()
            if not ifaces:
                self.interface_combo.addItem("未找到网卡，请安装 WinPcap/Npcap")
                self.status_bar.showMessage("未找到网络接口，请检查驱动安装")
            else:
                for iface in ifaces:
                    self.interface_combo.addItem(iface)
                self.status_bar.showMessage("就绪，请选择接口")
            write_log("_load_interfaces 完成")
        except Exception as e:
            write_log(f"_load_interfaces 异常: {e}")
            import traceback
            write_log(traceback.format_exc())
            QMessageBox.critical(self, "错误", f"获取网卡列表失败:\n{e}")

    def _interval_changed(self, value):
        interval = value / 10.0
        self.interval_label.setText(f"{interval:.1f} 秒")
        if self.worker and self.worker.isRunning():
            self._stop_capture()
            self._start_capture()

    def _toggle_promiscuous(self, checked):
        if checked:
            self.promiscuous_btn.setText("🔓 混杂模式开")
            self.promiscuous_btn.setStyleSheet("background-color: #c74e4e;")
        else:
            self.promiscuous_btn.setText("🔒 普通模式")
            self.promiscuous_btn.setStyleSheet("background-color: #45475a;")

    def _update_button_state(self):
        running = self.worker is not None and self.worker.isRunning()
        paused = self.worker is not None and self.worker._paused if running else False
        has_data = self.latest_stats.get('packet_count', 0) > 0 if self.latest_stats else False
        self.start_btn.setEnabled(not running and self.interface_combo.count() > 0)
        self.stop_btn.setEnabled(running)
        self.pause_btn.setEnabled(running)
        self.pause_btn.setText("▶ 继续" if paused else "⏸ 暂停")
        self.clear_btn.setEnabled(running or (self.worker is not None))
        self.export_btn.setEnabled(has_data)

    def _start_capture(self):
        if self.worker and self.worker.isRunning():
            return
        interface = self.interface_combo.currentText()
        if not interface or interface.startswith("未找到"):
            QMessageBox.warning(self, "提示", "请先选择有效的网络接口。")
            return
        interval = self.interval_slider.value() / 10.0
        promisc = self.promiscuous_btn.isChecked()

        self.worker = MonitorWorker()
        self.worker.set_params(interface, interval, promisc)
        self.worker.stats_updated.connect(self._update_display)
        self.worker.error_occurred.connect(self._on_error)
        self.worker.start()
        self.status_bar.showMessage(f"正在抓取 {interface} ...")
        self._update_button_state()
        self.trend_data.clear()
        self.trend_series_pkts.clear()
        self.trend_series_bytes.clear()

    def _stop_capture(self):
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.worker = None
        self.status_bar.showMessage("抓包已停止")
        self._update_button_state()

    def _toggle_pause(self):
        if not self.worker or not self.worker.isRunning():
            return
        if self.worker._paused:
            self.worker.resume()
            self.status_bar.showMessage("已继续")
        else:
            self.worker.pause()
            self.status_bar.showMessage("已暂停")
        self._update_button_state()

    def _clear_stats(self):
        if self.worker:
            # 使用 worker 提供的线程安全重置方法（修复8）
            self.worker.reset_counters()
        self.trend_data.clear()
        self.trend_series_pkts.clear()
        self.trend_series_bytes.clear()
        self.latest_stats = {}
        self._update_display({
            'packet_count': 0, 'byte_count': 0,
            'protocol_counts': {}, 'protocol_bytes': {},
            'rate_pkts': 0, 'rate_bytes': 0, 'elapsed': 0
        })
        self.status_bar.showMessage("统计数据已清空")
        self._update_button_state()

    def _update_display(self, stats):
        self.latest_stats = stats
        total_pkts = stats['packet_count']
        total_bytes = stats['byte_count']
        rate_pkts = stats['rate_pkts']
        rate_bytes = stats['rate_bytes']
        elapsed = stats.get('elapsed', 0)

        self.total_packets_label.setText(f"数据包: {total_pkts:,}")
        self.total_bytes_label.setText(f"字节: {total_bytes:,}")
        self.rate_pkts_label.setText(f"包速率: {rate_pkts:.1f} pkt/s")
        self.rate_bytes_label.setText(self._format_bytes_rate(rate_bytes))
        self.elapsed_label.setText(f"已运行: {int(elapsed)} 秒")

        proto_counts = stats['protocol_counts']
        proto_bytes = stats['protocol_bytes']
        self.proto_table.setRowCount(len(proto_counts))
        for row, proto in enumerate(sorted(proto_counts.keys())):
            self.proto_table.setItem(row, 0, QTableWidgetItem(proto))
            self.proto_table.setItem(row, 1, QTableWidgetItem(f"{proto_counts[proto]:,}"))
            self.proto_table.setItem(row, 2, QTableWidgetItem(f"{proto_bytes.get(proto,0):,}"))
        self.proto_table.resizeColumnsToContents()

        self._update_chart(proto_counts)

        if elapsed > 0:
            now = QDateTime.currentDateTime()
            self.trend_data.append((now, rate_pkts, rate_bytes / 1024.0))
            self.trend_series_pkts.clear()
            self.trend_series_bytes.clear()
            for t, p, b in self.trend_data:
                self.trend_series_pkts.append(t.toMSecsSinceEpoch(), p)
                self.trend_series_bytes.append(t.toMSecsSinceEpoch(), b)
            if self.trend_data:
                first_time = self.trend_data[0][0]
                last_time = self.trend_data[-1][0]
                self.trend_chart.axes(Qt.Horizontal)[0].setRange(first_time, last_time)
                max_p = max(p for _, p, _ in self.trend_data) if self.trend_data else 1
                max_b = max(b for _, _, b in self.trend_data) if self.trend_data else 1
                self.trend_chart.axes(Qt.Vertical)[0].setRange(0, max(1, max_p * 1.2))
                self.trend_chart.axes(Qt.Vertical)[1].setRange(0, max(1, max_b * 1.2))

        self._update_button_state()

    def _format_bytes_rate(self, rate):
        if rate < 1024:
            return f"字节速率: {rate:.1f} B/s"
        elif rate < 1024*1024:
            return f"字节速率: {rate/1024:.1f} KB/s"
        else:
            return f"字节速率: {rate/(1024*1024):.1f} MB/s"

    def _update_chart(self, proto_counts):
        series = QPieSeries()
        colors = {
            "TCP": QColor(94, 129, 172),
            "UDP": QColor(234, 67, 53),
            "ICMP": QColor(251, 188, 5),
            "其他IP": QColor(52, 168, 83),
            "非IP": QColor(174, 124, 202)
        }
        for proto, count in proto_counts.items():
            if count > 0:
                slice_ = series.append(proto, count)
                slice_.setLabelVisible(True)
                slice_.setColor(colors.get(proto, QColor(200, 200, 200)))
        if not series.slices():
            series.append("无数据", 1)
            series.slices()[0].setLabelVisible(False)
        chart = QChart()
        chart.addSeries(series)
        chart.setTitle("协议分布 (包数)")
        chart.setAnimationOptions(QChart.SeriesAnimations)
        chart.setTheme(QChart.ChartThemeDark)
        chart.legend().setVisible(True)
        chart.legend().setAlignment(Qt.AlignBottom)
        self.chart_view.setChart(chart)

    def _on_error(self, msg):
        self.status_bar.showMessage(f"错误: {msg}")
        QMessageBox.critical(self, "抓包错误", msg)
        self._stop_capture()

    # ---------- 自动导出 ----------
    def _setup_auto_export(self):
        write_log("_setup_auto_export 开始")
        self.auto_export_timer = QTimer()
        self.auto_export_timer.timeout.connect(self._auto_export)
        if self.config.get('auto_export_enabled', False):
            interval = self.config.get('auto_export_interval', 3600) * 1000
            self.auto_export_timer.start(interval)
            self.status_bar.showMessage(f"自动导出已开启（间隔 {interval//60000} 分钟）")
        else:
            self.auto_export_timer.stop()
        write_log("_setup_auto_export 完成")

    def _auto_export(self):
        if not self.latest_stats or self.latest_stats.get('packet_count', 0) == 0:
            return
        export_dir = self.config.get('auto_export_path', os.path.expanduser("~/Documents/流量报表"))
        if not os.path.exists(export_dir):
            try:
                os.makedirs(export_dir)
            except:
                return
        filename = f"auto_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        filepath = os.path.join(export_dir, filename)
        try:
            proto_counts = self.latest_stats.get('protocol_counts', {})
            proto_bytes = self.latest_stats.get('protocol_bytes', {})
            protocols = {}
            for proto in set(list(proto_counts.keys()) + list(proto_bytes.keys())):
                protocols[proto] = {'packets': proto_counts.get(proto, 0), 'bytes': proto_bytes.get(proto, 0)}
            trend_points = []
            for t, p, b in self.trend_data:
                trend_points.append({'time': t.toPyDateTime() if hasattr(t, 'toPyDateTime') else datetime.now(),
                                     'pkt_rate': p, 'byte_rate': b})
            now = datetime.now()
            # 修复3：使用 timedelta
            start_time = now - timedelta(seconds=self.latest_stats.get('elapsed', 0) or 0)
            export_data = {
                'timestamp_start': start_time,
                'timestamp_end': now,
                'duration_sec': self.latest_stats.get('elapsed', 0),
                'total_packets': self.latest_stats.get('packet_count', 0),
                'total_bytes': self.latest_stats.get('byte_count', 0),
                'protocols': protocols,
                'trend': trend_points
            }
            export_csv(export_data, filepath)
            self.status_bar.showMessage(f"自动导出: {os.path.basename(filepath)}")
        except Exception as e:
            self.status_bar.showMessage(f"自动导出失败: {e}")

    # ---------- 手动导出 ----------
    def _export_report(self):
        if not self.latest_stats or self.latest_stats.get('packet_count', 0) == 0:
            QMessageBox.information(self, "提示", "暂无统计数据，请先开始抓包。")
            return

        proto_counts = self.latest_stats.get('protocol_counts', {})
        proto_bytes = self.latest_stats.get('protocol_bytes', {})
        protocols = {}
        for proto in set(list(proto_counts.keys()) + list(proto_bytes.keys())):
            protocols[proto] = {'packets': proto_counts.get(proto, 0), 'bytes': proto_bytes.get(proto, 0)}
        trend_points = []
        for t, p, b in self.trend_data:
            trend_points.append({'time': t.toPyDateTime() if hasattr(t, 'toPyDateTime') else datetime.now(),
                                 'pkt_rate': p, 'byte_rate': b})
        now = datetime.now()
        # 修复3：使用 timedelta
        start_time = now - timedelta(seconds=self.latest_stats.get('elapsed', 0) or 0)
        export_data = {
            'timestamp_start': start_time,
            'timestamp_end': now,
            'duration_sec': self.latest_stats.get('elapsed', 0),
            'total_packets': self.latest_stats.get('packet_count', 0),
            'total_bytes': self.latest_stats.get('byte_count', 0),
            'protocols': protocols,
            'trend': trend_points
        }

        default_name = f"流量报表_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        filepath, selected_filter = QFileDialog.getSaveFileName(
            self,
            "保存报表",
            os.path.join(os.path.expanduser("~"), "Documents", default_name),
            "CSV 文件 (*.csv);;HTML 文件 (*.html)"
        )
        if not filepath:
            return
        try:
            if filepath.endswith('.csv') or selected_filter.startswith('CSV'):
                export_csv(export_data, filepath)
                self.status_bar.showMessage(f"CSV 报表已导出: {os.path.basename(filepath)}")
            elif filepath.endswith('.html') or selected_filter.startswith('HTML'):
                export_html(export_data, filepath)
                self.status_bar.showMessage(f"HTML 报表已导出: {os.path.basename(filepath)}")
            else:
                if '.' not in filepath:
                    filepath += '.csv'
                    export_csv(export_data, filepath)
                    self.status_bar.showMessage(f"CSV 报表已导出: {os.path.basename(filepath)}")
                else:
                    raise ValueError("不支持的文件格式")
            QMessageBox.information(self, "导出成功", f"报表已保存至：{filepath}")
        except Exception as e:
            QMessageBox.critical(self, "导出失败", f"无法导出报表：{str(e)}")
            self.status_bar.showMessage("导出失败")

    # ---------- 关闭事件 ----------
    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            write_log("关闭窗口，停止抓包...")
            self.worker.stop()
            self.worker = None

        if self.config.get('close_to_tray', True):
            event.ignore()
            self.hide()
            # 修复2：QSystemTrayIcon 已导入
            self.tray.showMessage("流量监控", "程序已最小化到系统托盘，双击托盘图标可恢复。", QSystemTrayIcon.Information, 3000)
        else:
            event.accept()
            QCoreApplication.quit()

# ---------- 主入口 ----------
def main():
    write_log("main() 开始")
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    dark_palette = QPalette()
    dark_palette.setColor(QPalette.Window, QColor(30, 30, 46))
    dark_palette.setColor(QPalette.WindowText, Qt.white)
    dark_palette.setColor(QPalette.Base, QColor(30, 30, 46))
    dark_palette.setColor(QPalette.AlternateBase, QColor(49, 50, 68))
    dark_palette.setColor(QPalette.ToolTipBase, Qt.white)
    dark_palette.setColor(QPalette.ToolTipText, Qt.white)
    dark_palette.setColor(QPalette.Text, Qt.white)
    dark_palette.setColor(QPalette.Button, QColor(49, 50, 68))
    dark_palette.setColor(QPalette.ButtonText, Qt.white)
    dark_palette.setColor(QPalette.BrightText, Qt.red)
    dark_palette.setColor(QPalette.Link, QColor(94, 129, 172))
    dark_palette.setColor(QPalette.Highlight, QColor(94, 129, 172))
    dark_palette.setColor(QPalette.HighlightedText, Qt.black)
    app.setPalette(dark_palette)
    write_log("QApplication 创建完成")

    if not is_admin():
        if platform.system() == 'Windows':
            reply = QMessageBox.question(
                None, "需要管理员权限",
                "网络流量监控需要管理员权限才能抓包。\n\n是否以管理员身份重新启动程序？",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                if relaunch_as_admin():
                    sys.exit(0)
                else:
                    QMessageBox.critical(None, "错误", "无法以管理员身份重启。")
                    sys.exit(1)
            else:
                QMessageBox.warning(None, "权限不足", "未获得管理员权限，程序将退出。")
                sys.exit(0)
        else:
            QMessageBox.warning(None, "权限不足", "请使用 sudo 或以 root 身份运行。")
            sys.exit(0)

    write_log("创建启动画面...")
    splash = SplashScreen()
    splash.show()
    splash.set_status("正在加载网卡列表...")
    write_log("启动画面已显示")

    # 修复1 & 4：使用外层列表持有 window 引用，避免回收
    window_holder = []

    def create_main():
        write_log("create_main() 被调用")
        w = MainWindow()
        window_holder.append(w)          # 防止垃圾回收
        write_log("主窗口创建完成，隐藏启动画面")
        splash.hide()
        w.show()
        write_log("主窗口已显示")
        # 删除内部的 app.exec_()，避免双重事件循环

    QTimer.singleShot(1000, create_main)
    write_log("启动定时器已设置")
    sys.exit(app.exec_())                # 唯一的事件循环

if __name__ == "__main__":
    main()