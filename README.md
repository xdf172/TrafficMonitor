# 🚀 网络流量监控 v3.3

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux-lightgrey)](https://github.com/XDF172/流量监控_V5)

> 企业级实时网络流量监控工具，支持协议分析、趋势图表、系统托盘及报表导出。

## ✨ 功能特性
- 📊 **实时统计**：数据包总数、字节数、包速率、字节速率，运行时长
- 🎨 **协议分布**：TCP/UDP/ICMP/其他IP/非IP 占比饼图
- 📈 **趋势分析**：最近 60 秒包速率与字节速率折线图
- 🖥️ **系统托盘**：后台运行、显示/隐藏、开机自启动
- 📤 **报表导出**：支持 CSV 和 HTML 格式，一键导出统计数据
- ⏯️ **灵活控制**：开始/停止/暂停/继续/清空统计
- 🌙 **暗色主题**：企业级视觉风格，护眼且专业

## 🛠️ 系统要求
- **操作系统**：Windows 10/11（macOS/Linux 可运行但未打包）
- **抓包驱动**：WinPcap 或 Npcap（[下载 Npcap](https://npcap.com/)）
- **Python 环境**（源码运行）：Python 3.11+，依赖见 `requirements.txt`

## 📦 快速开始（直接运行）
1. 下载最新 Release 中的 [流量监控_v3.3_win64.zip] https://github.com/XDF172/TrafficMonitor/releases/download/v3.3/_v3.3_win64.zip
2. 确保已安装 [Npcap](https://npcap.com/)（勾选 WinPcap 兼容模式）
3. **右键** `流量监控.exe` → **以管理员身份运行**
4. 选择网卡，点击 **“开始抓包”**

## 🧪 源码运行与打包
### 环境准备
```bash
git clone https://github.com/XDF172/流量监控_V5.git
cd 流量监控_V5
pip install -r requirements.txt
