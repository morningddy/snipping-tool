#!/usr/bin/env python3
"""
诊断脚本 - 检查运行环境并找出启动失败的原因
"""

import sys
import traceback

log_file = open('diagnose.log', 'w', encoding='utf-8')

def log(msg):
    print(msg)
    log_file.write(msg + '\n')
    log_file.flush()

log("=" * 50)
log("Screen to GIF 诊断工具")
log("=" * 50)
log(f"Python: {sys.version}")
log(f"Platform: {sys.platform}")
log(f"Executable: {sys.executable}")
log("")

# 测试1: 基本导入
log("[测试1] 检查基本模块导入...")
try:
    import tkinter as tk
    log("  ✓ tkinter 导入成功")
except Exception as e:
    log(f"  ✗ tkinter 导入失败: {e}")
    traceback.print_exc(file=log_file)

try:
    from PIL import ImageGrab, Image
    log("  ✓ Pillow 导入成功")
except Exception as e:
    log(f"  ✗ Pillow 导入失败: {e}")
    traceback.print_exc(file=log_file)

try:
    import subprocess, threading, time, os, json
    log("  ✓ 标准库导入成功")
except Exception as e:
    log(f"  ✗ 标准库导入失败: {e}")

# 测试2: 创建Tk根窗口
log("")
log("[测试2] 检查Tkinter窗口创建...")
try:
    root = tk.Tk()
    log("  ✓ tk.Tk() 创建成功")
    
    # 尝试创建简单窗口
    root.title("诊断测试")
    root.geometry("300x100")
    label = tk.Label(root, text="如果看到这个窗口，Tkinter正常！")
    label.pack(pady=20)
    
    # 使用after在2秒后关闭
    root.after(2000, root.destroy)
    log("  ✓ 窗口组件创建成功")
    
    log("  窗口将显示2秒后自动关闭...")
    root.mainloop()
    log("  ✓ mainloop() 正常运行")
    
except Exception as e:
    log(f"  ✗ Tkinter窗口创建失败: {e}")
    traceback.print_exc(file=log_file)

# 测试3: 检查关键文件
log("")
log("[测试3] 检查项目文件...")
import os
script_dir = os.path.dirname(os.path.abspath(__file__))

files_to_check = ['main.py', 'region_selector.py', 'ffmpeg.exe']
for filename in files_to_check:
    filepath = os.path.join(script_dir, filename)
    if os.path.exists(filepath):
        size = os.path.getsize(filepath)
        log(f"  ✓ {filename} 存在 ({size:,} 字节)")
    else:
        log(f"  ✗ {filename} 缺失")

# 测试4: 尝试运行main.py的核心逻辑
log("")
log("[测试4] 尝试初始化主程序...")
try:
    # 先导入模块
    sys.path.insert(0, script_dir)
    import main as main_module
    log("  ✓ main.py 导入成功")
    
    # 尝试创建应用（但不运行mainloop）
    root = tk.Tk()
    log("  ✓ tk.Tk() 创建成功")
    
    app = main_module.ScreenToGIFApp(root)
    log("  ✓ ScreenToGIFApp 初始化成功")
    
    root.destroy()
    log("  ✓ 清理成功")
    
except Exception as e:
    log(f"  ✗ 主程序初始化失败: {e}")
    traceback.print_exc(file=log_file)

log("")
log("=" * 50)
log("诊断完成")
log("=" * 50)
log("")
log("如果看到大量 ✓，说明环境正常，")
log("问题可能是启动脚本或其他原因。")
log("")
log("如果看到 ✗，请根据错误信息修复。")
log("")
log(f"详细日志已保存到: {os.path.abspath('diagnose.log')}")

log_file.close()

# 保持窗口打开
input("\n按Enter键退出...")
