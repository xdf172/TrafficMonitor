# -*- coding: utf-8 -*-
"""
核心监控模块 - 线程安全统计 + 抓取工作线程
"""

import threading
import time
from typing import Dict, Optional
from PyQt5.QtCore import QThread, pyqtSignal


class TrafficStats:
    """线程安全的流量统计器"""
    def __init__(self):
        self._lock = threading.Lock()
        self.packet_count = 0
        self.byte_count = 0
        self.protocol_counts: Dict[str, int] = {}
        self.protocol_bytes: Dict[str, int] = {}

    @staticmethod
    def _get_protocol(packet) -> str:
        if packet.haslayer('TCP'):
            return 'TCP'
        if packet.haslayer('UDP'):
            return 'UDP'
        if packet.haslayer('ICMP'):
            return 'ICMP'
        if packet.haslayer('IP'):
            return '其他IP'
        return '非IP'

    def update(self, packet, size: int) -> None:
        with self._lock:
            self.packet_count += 1
            self.byte_count += size
            proto = self._get_protocol(packet)
            self.protocol_counts[proto] = self.protocol_counts.get(proto, 0) + 1
            self.protocol_bytes[proto] = self.protocol_bytes.get(proto, 0) + size

    def get_snapshot(self) -> dict:
        with self._lock:
            return {
                'packet_count': self.packet_count,
                'byte_count': self.byte_count,
                'protocol_counts': self.protocol_counts.copy(),
                'protocol_bytes': self.protocol_bytes.copy(),
            }

    def reset(self) -> None:
        with self._lock:
            self.packet_count = 0
            self.byte_count = 0
            self.protocol_counts.clear()
            self.protocol_bytes.clear()


class MonitorWorker(QThread):
    stats_updated = pyqtSignal(dict)
    error_occurred = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._running = False
        self._paused = False
        self._interface = ""
        self._promiscuous = False
        self._interval = 1.0
        self._stats = TrafficStats()
        self._last_packet_count = 0
        self._last_byte_count = 0
        self._last_time = 0.0
        self._start_time = 0.0
        self._scapy_loaded = False
        self._scapy = None
        self._lock = threading.Lock()   # 用于保护重置操作

    def _ensure_scapy(self):
        if self._scapy_loaded:
            return
        try:
            import importlib
            self._scapy = importlib.import_module('scapy.all')
            # TCP/UDP/ICMP 已是内置，无需 load_contrib
            self._scapy_loaded = True
        except ImportError as e:
            self.error_occurred.emit(f"Scapy 库未安装，请执行: pip install scapy\n{str(e)}")
            raise

    def set_params(self, interface: str, interval: float, promiscuous: bool = False):
        self._interface = interface
        self._interval = interval
        self._promiscuous = promiscuous

    def pause(self):
        self._paused = True

    def resume(self):
        self._paused = False

    # 修复8：提供线程安全的重置方法
    def reset_counters(self):
        with self._lock:
            self._stats.reset()
            self._last_packet_count = 0
            self._last_byte_count = 0
            self._last_time = time.time()
            self._start_time = self._last_time

    def stop(self):
        self._running = False
        # 修复9：增加等待时间，超时后强制终止
        if not self.wait(2000):
            self.terminate()
            self.wait()

    def run(self):
        try:
            self._ensure_scapy()
        except Exception as e:
            return

        scapy = self._scapy
        self._running = True
        self._paused = False
        self._stats.reset()
        self._last_packet_count = 0
        self._last_byte_count = 0
        self._last_time = time.time()
        self._start_time = self._last_time

        def packet_callback(packet):
            if not self._running or self._paused:
                return
            try:
                size = len(packet)
                self._stats.update(packet, size)
            except Exception as e:
                self.error_occurred.emit(f"处理数据包时出错: {e}")

        while self._running:
            if self._paused:
                time.sleep(0.1)
                continue

            try:
                scapy.sniff(
                    iface=self._interface,
                    prn=packet_callback,
                    store=False,
                    timeout=0.5,
                    promisc=self._promiscuous
                )
            except Exception as e:
                self.error_occurred.emit(f"抓包出错: {e}")
                self._running = False
                break

            now = time.time()
            if now - self._last_time >= self._interval:
                snap = self._stats.get_snapshot()
                delta_pkts = snap['packet_count'] - self._last_packet_count
                delta_bytes = snap['byte_count'] - self._last_byte_count
                delta_time = now - self._last_time
                snap['rate_pkts'] = delta_pkts / delta_time if delta_time > 0 else 0
                snap['rate_bytes'] = delta_bytes / delta_time if delta_time > 0 else 0
                snap['elapsed'] = now - self._start_time

                self.stats_updated.emit(snap)

                self._last_packet_count = snap['packet_count']
                self._last_byte_count = snap['byte_count']
                self._last_time = now


def get_interface_list():
    try:
        import importlib
        scapy = importlib.import_module('scapy.all')
        return scapy.get_if_list()
    except ImportError:
        return []