# -*- coding: utf-8 -*-
"""报表导出模块 - 支持 CSV 和 HTML 格式"""

import csv
import os
from datetime import datetime
from typing import Dict, List, Any

def export_csv(data: Dict[str, Any], filepath: str) -> None:
    try:
        with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            writer.writerow(['统计项', '数值'])
            writer.writerow(['开始时间', data['timestamp_start'].strftime('%Y-%m-%d %H:%M:%S')])
            writer.writerow(['结束时间', data['timestamp_end'].strftime('%Y-%m-%d %H:%M:%S')])
            writer.writerow(['持续时间(秒)', f"{data['duration_sec']:.1f}"])
            writer.writerow(['总包数', data['total_packets']])
            writer.writerow(['总字节数', data['total_bytes']])
            writer.writerow([])
            writer.writerow(['协议', '包数', '字节数'])
            for proto, stats in data['protocols'].items():
                writer.writerow([proto, stats['packets'], stats['bytes']])
            writer.writerow([])
            writer.writerow(['时间', '包速率(pkt/s)', '字节速率(KB/s)'])
            for point in data['trend']:
                writer.writerow([
                    point['time'].strftime('%H:%M:%S'),
                    f"{point['pkt_rate']:.2f}",
                    f"{point['byte_rate']:.2f}"
                ])
    except Exception as e:
        raise IOError(f"CSV 导出失败: {e}")

def export_html(data: Dict[str, Any], filepath: str) -> None:
    html_template = """<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"><title>流量统计报表</title>
<style>
body { background-color: #1e1e2e; color: #cdd6f4; font-family: 'Segoe UI', 'Microsoft YaHei', sans-serif; padding: 20px; }
h1, h2 { color: #89b4fa; }
table { border-collapse: collapse; width: 100%; margin-bottom: 20px; }
th, td { border: 1px solid #45475a; padding: 8px 12px; text-align: left; }
th { background-color: #313244; color: #cdd6f4; }
tr:nth-child(even) { background-color: #313244; }
tr:hover { background-color: #45475a; }
.summary { background-color: #313244; padding: 15px; border-radius: 8px; }
.footer { color: #6c7086; font-size: 0.9em; margin-top: 30px; }
</style>
</head>
<body>
<h1>📊 网络流量统计报表</h1>
<div class="summary">
<p><strong>开始时间：</strong>{start}</p>
<p><strong>结束时间：</strong>{end}</p>
<p><strong>持续时间：</strong>{duration} 秒</p>
<p><strong>总包数：</strong>{total_pkts}</p>
<p><strong>总字节数：</strong>{total_bytes}</p>
</div>
<h2>📈 协议分布</h2>
<table>
<tr><th>协议</th><th>包数</th><th>字节数</th></tr>
{proto_rows}
</table>
<h2>📉 速率趋势（最近60秒）</h2>
<table>
<tr><th>时间</th><th>包速率 (pkt/s)</th><th>字节速率 (KB/s)</th></tr>
{trend_rows}
</table>
<div class="footer">生成时间：{gen_time}</div>
</body>
</html>
"""
    proto_rows = ""
    for proto, stats in data['protocols'].items():
        proto_rows += f"<tr><td>{proto}</td><td>{stats['packets']}</td><td>{stats['bytes']}</td></tr>\n"
    trend_rows = ""
    for point in data['trend']:
        trend_rows += f"<tr><td>{point['time'].strftime('%H:%M:%S')}</td><td>{point['pkt_rate']:.2f}</td><td>{point['byte_rate']:.2f}</td></tr>\n"
    content = html_template.format(
        start=data['timestamp_start'].strftime('%Y-%m-%d %H:%M:%S'),
        end=data['timestamp_end'].strftime('%Y-%m-%d %H:%M:%S'),
        duration=f"{data['duration_sec']:.1f}",
        total_pkts=data['total_packets'],
        total_bytes=data['total_bytes'],
        proto_rows=proto_rows,
        trend_rows=trend_rows or "<tr><td colspan='3'>无趋势数据</td></tr>",
        gen_time=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    )
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
    except Exception as e:
        raise IOError(f"HTML 导出失败: {e}")