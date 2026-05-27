#!/usr/bin/env python3
"""
Screen to GIF - Windows端截图/录屏转GIF工具
使用Python + Tkinter开发
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import subprocess
import threading
import time
import os
import sys
from pathlib import Path
import json
import tempfile

# 导入截图库
try:
    from PIL import ImageGrab
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    print("警告: Pillow 未安装，截图功能将不可用")

# 导入区域选择工具
try:
    from region_selector import RegionSelector
    REGION_SELECTOR_AVAILABLE = True
except ImportError:
    REGION_SELECTOR_AVAILABLE = False
    print("警告: region_selector 未安装，区域选择功能将不可用")


def get_ffmpeg_path():
    """获取ffmpeg路径"""
    local = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ffmpeg.exe")
    if os.path.exists(local):
        return local
    return "ffmpeg"


def parse_ffmpeg_error(stderr_text):
    """解析FFmpeg错误信息，过滤掉版本/版权信息，只保留真正的错误"""
    if not stderr_text:
        return "未知错误"
    
    lines = stderr_text.strip().split('\n')
    error_lines = []
    
    for line in lines:
        line = line.strip()
        # 跳过版本/版权/配置信息行
        if any(skip in line for skip in [
            'ffmpeg version', 'Copyright', 'built with', 'configuration:',
            'libavutil', 'libavcodec', 'libavformat', 'libavdevice',
            'libavfilter', 'libswscale', 'libswresample', 'libpostproc',
            'Press [q] to stop', 'frame=', 'fps=', 'size=', 'time=',
            'bitrate=', 'speed='
        ]):
            continue
        # 收集真正的错误信息
        if line and not line.startswith('  '):
            error_lines.append(line)
    
    if error_lines:
        # 返回最后几行（通常包含真正的错误）
        return '\n'.join(error_lines[-5:])
    
    return stderr_text[:500]  # 如果无法解析，返回前500字符


class ScreenToGIFApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Screen to GIF - 截图/录屏工具")
        self.root.geometry("900x650")
        self.root.minsize(700, 500)
        
        # 状态变量
        self.is_recording = False
        self.record_process = None
        self.record_thread = None
        self.output_dir = str(Path.home() / "Desktop")
        self.settings_file = Path.home() / ".screentogif_settings.json"
        
        # 加载设置
        self.load_settings()
        
        # 创建UI
        self.create_widgets()
        
    def load_settings(self):
        """加载设置"""
        try:
            if self.settings_file.exists():
                with open(self.settings_file, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
                    self.output_dir = settings.get('output_dir', str(Path.home() / "Desktop"))
        except Exception as e:
            print(f"加载设置失败: {e}")
            
    def save_settings(self):
        """保存设置"""
        try:
            settings = {'output_dir': self.output_dir}
            with open(self.settings_file, 'w', encoding='utf-8') as f:
                json.dump(settings, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存设置失败: {e}")
        
    def create_widgets(self):
        # 创建笔记本（标签页）
        notebook = ttk.Notebook(self.root)
        notebook.pack(expand=True, fill='both', padx=10, pady=10)
        
        # 截图标签页
        screenshot_frame = ttk.Frame(notebook)
        notebook.add(screenshot_frame, text="截图")
        self.create_screenshot_tab(screenshot_frame)
        
        # 录屏标签页
        record_frame = ttk.Frame(notebook)
        notebook.add(record_frame, text="录屏")
        self.create_record_tab(record_frame)
        
        # 设置标签页
        settings_frame = ttk.Frame(notebook)
        notebook.add(settings_frame, text="设置")
        self.create_settings_tab(settings_frame)
        
    def create_screenshot_tab(self, parent):
        # 标题
        title = ttk.Label(parent, text="截图", font=("Microsoft YaHei", 18, "bold"))
        title.pack(pady=15)
        
        desc = ttk.Label(parent, text="截图将自动保存到输出目录", font=("Microsoft YaHei", 10))
        desc.pack(pady=5)
        
        # 按钮框架
        btn_frame = ttk.Frame(parent)
        btn_frame.pack(pady=25)
        
        # 区域截图按钮
        region_btn = ttk.Button(btn_frame, text="区域截图 (3秒准备)", 
                                command=lambda: self.screenshot_region(delay=3), 
                                width=25)
        region_btn.grid(row=0, column=0, padx=10, pady=10)
        
        region_now_btn = ttk.Button(btn_frame, text="区域截图 (立即)", 
                                    command=lambda: self.screenshot_region(delay=0), 
                                    width=25)
        region_now_btn.grid(row=0, column=1, padx=10, pady=10)
        
        fullscreen_btn = ttk.Button(btn_frame, text="全屏截图", 
                                    command=self.screenshot_fullscreen, 
                                    width=25)
        fullscreen_btn.grid(row=1, column=0, padx=10, pady=10)
        
        window_btn = ttk.Button(btn_frame, text="窗口截图 (开发中)", 
                                command=self.screenshot_window, 
                                width=25)
        window_btn.grid(row=1, column=1, padx=10, pady=10)
        
        # 状态标签
        self.screenshot_status = ttk.Label(parent, text="就绪", 
                                          font=("Microsoft YaHei", 10), foreground="green")
        self.screenshot_status.pack(pady=20)
        
        # 输出目录显示
        dir_label = ttk.Label(parent, text=f"输出目录: {self.output_dir}", 
                             font=("Microsoft YaHei", 9), foreground="gray")
        dir_label.pack(pady=5)
        
    def create_record_tab(self, parent):
        """创建录屏标签页，带滚动条防止内容被截断"""
        # 使用Canvas + Scrollbar实现滚动
        canvas = tk.Canvas(parent, highlightthickness=0)
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw", width=860)
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # 鼠标滚轮支持
        def on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", on_mousewheel)
        self.record_canvas = canvas  # 保存引用以便解除绑定

        # 标题
        title = ttk.Label(scrollable_frame, text="录屏", font=("Microsoft YaHei", 18, "bold"))
        title.pack(pady=10)

        desc = ttk.Label(scrollable_frame, text="设置参数后直接录制，输出GIF或MP4", font=("Microsoft YaHei", 10))
        desc.pack(pady=2)

        # === 录制区域 ===
        area_frame = ttk.LabelFrame(scrollable_frame, text="录制区域", padding=10)
        area_frame.pack(pady=6, padx=15, fill="x")

        self.record_area = tk.StringVar(value="fullscreen")
        ttk.Radiobutton(area_frame, text="全屏录制", variable=self.record_area,
                        value="fullscreen").pack(anchor="w", pady=1)
        ttk.Radiobutton(area_frame, text="区域录制 (开发中)", variable=self.record_area,
                        value="region").pack(anchor="w", pady=1)

        # === 输出格式 ===
        format_frame = ttk.LabelFrame(scrollable_frame, text="输出格式", padding=10)
        format_frame.pack(pady=6, padx=15, fill="x")

        self.record_format = tk.StringVar(value="gif")
        ttk.Radiobutton(format_frame, text="GIF (动图) - 适合分享",
                        variable=self.record_format, value="gif").pack(anchor="w", pady=1)
        ttk.Radiobutton(format_frame, text="MP4 (视频) - 高质量",
                        variable=self.record_format, value="mp4").pack(anchor="w", pady=1)

        # === GIF设置 (仅GIF格式有效) ===
        gif_settings_frame = ttk.LabelFrame(scrollable_frame, text="GIF设置", padding=10)
        gif_settings_frame.pack(pady=6, padx=15, fill="x")

        # GIF分辨率
        ttk.Label(gif_settings_frame, text="分辨率:").grid(row=0, column=0, sticky="w", pady=3)
        self.gif_resolution = tk.StringVar(value="720")
        res_combo = ttk.Combobox(gif_settings_frame, textvariable=self.gif_resolution,
                                 values=["480", "720", "1080", "original"],
                                 state="readonly", width=15)
        res_combo.grid(row=0, column=1, sticky="w", padx=5)
        ttk.Label(gif_settings_frame, text="(480p/720p/1080p/原始)").grid(row=0, column=2, sticky="w")

        # GIF帧率
        ttk.Label(gif_settings_frame, text="GIF帧率:").grid(row=1, column=0, sticky="w", pady=3)
        self.gif_fps = tk.IntVar(value=10)
        fps_combo = ttk.Combobox(gif_settings_frame, textvariable=self.gif_fps,
                                 values=[5, 10, 15, 20, 30],
                                 state="readonly", width=15)
        fps_combo.grid(row=1, column=1, sticky="w", padx=5)
        ttk.Label(gif_settings_frame, text="FPS (建议10-15)").grid(row=1, column=2, sticky="w")

        # === 录制帧率 ===
        fps_frame = ttk.LabelFrame(scrollable_frame, text="录制帧率 (FPS)", padding=10)
        fps_frame.pack(pady=6, padx=15, fill="x")

        self.fps_var = tk.IntVar(value=30)
        fps_scale = ttk.Scale(fps_frame, from_=5, to=60, variable=self.fps_var,
                             orient="horizontal", length=300)
        fps_scale.pack(fill="x", padx=10, pady=3)
        self.fps_label = ttk.Label(fps_frame, text="30 FPS", font=("Microsoft YaHei", 10))
        self.fps_label.pack()
        fps_scale.configure(command=self.update_fps_label)

        # === 控制按钮 ===
        control_frame = ttk.Frame(scrollable_frame)
        control_frame.pack(pady=15)

        self.record_btn = ttk.Button(control_frame, text="开始录制",
                                    command=self.toggle_record, width=20)
        self.record_btn.grid(row=0, column=0, padx=10)

        # 录制计时器
        self.timer_label = ttk.Label(control_frame, text="",
                                     font=("Microsoft YaHei", 14, "bold"),
                                     foreground="red")
        self.timer_label.grid(row=0, column=1, padx=20)

        # 状态标签
        self.record_status = ttk.Label(scrollable_frame, text="就绪 - 点击开始录制",
                                      font=("Microsoft YaHei", 10), foreground="green")
        self.record_status.pack(pady=5)
        
    def create_settings_tab(self, parent):
        # 标题
        title = ttk.Label(parent, text="设置", font=("Microsoft YaHei", 18, "bold"))
        title.pack(pady=15)
        
        # 输出目录
        dir_frame = ttk.LabelFrame(parent, text="输出目录", padding=10)
        dir_frame.pack(pady=10, padx=20, fill="x")
        
        self.output_dir_var = tk.StringVar(value=self.output_dir)
        ttk.Entry(dir_frame, textvariable=self.output_dir_var, width=60).pack(side="left", 
                                                                              padx=5, fill="x", expand=True)
        ttk.Button(dir_frame, text="选择...", command=self.select_output_dir).pack(side="left", padx=5)
        
        # 保存按钮
        save_btn = ttk.Button(parent, text="保存设置", command=self.save_settings_clicked, width=20)
        save_btn.pack(pady=20)
        
        # 使用说明
        shortcut_frame = ttk.LabelFrame(parent, text="使用说明", padding=10)
        shortcut_frame.pack(pady=10, padx=20, fill="x")
        
        instructions = [
            "截图功能:",
            "  区域截图 - 拖拽鼠标选择截图区域",
            "  全屏截图 - 立即截取整个屏幕",
            "",
            "录屏功能:",
            "  选择输出格式 (GIF或MP4)",
            "  设置录制参数",
            "  点击开始录制，再次点击停止",
            "  选择GIF格式时，录制后自动转换为GIF",
        ]
        
        for line in instructions:
            ttk.Label(shortcut_frame, text=line, anchor="w").pack(fill="x", pady=1)
        
        # 关于信息
        about_frame = ttk.LabelFrame(parent, text="关于", padding=10)
        about_frame.pack(pady=10, padx=20, fill="x")
        
        ttk.Label(about_frame, text="Screen to GIF v1.1", 
                  font=("Microsoft YaHei", 10, "bold")).pack(anchor="w", pady=2)
        ttk.Label(about_frame, text="使用 Python + Tkinter + FFmpeg 开发", 
                  anchor="w").pack(anchor="w", pady=2)
        
    def screenshot_region(self, delay=3):
        """区域截图"""
        if not PIL_AVAILABLE:
            messagebox.showerror("错误", "Pillow 未安装，无法截图")
            return
        
        if not REGION_SELECTOR_AVAILABLE:
            messagebox.showerror("错误", "region_selector 未安装")
            return
            
        if delay > 0:
            self.screenshot_status.config(text=f"{delay}秒后开始选择区域...", foreground="blue")
            self.root.update()
            time.sleep(delay)
        
        try:
            self.root.withdraw()
            self.screenshot_status.config(text="请拖拽鼠标选择区域...", foreground="blue")
            
            selector = RegionSelector()
            region = selector.select_region()
            
            if region:
                left, top, right, bottom = region
                screenshot = ImageGrab.grab(bbox=(left, top, right, bottom))
                
                timestamp = int(time.time())
                output_path = os.path.join(self.output_dir, f"screenshot_{timestamp}.png")
                screenshot.save(output_path)
                
                self.screenshot_status.config(text=f"已保存: {os.path.basename(output_path)}", 
                                            foreground="green")
                messagebox.showinfo("成功", f"截图已保存:\n{output_path}")
            else:
                self.screenshot_status.config(text="已取消", foreground="orange")
            
            self.root.deiconify()
            
        except Exception as e:
            self.screenshot_status.config(text=f"失败: {str(e)}", foreground="red")
            self.root.deiconify()
            
    def screenshot_fullscreen(self):
        """全屏截图"""
        if not PIL_AVAILABLE:
            messagebox.showerror("错误", "Pillow 未安装，无法截图")
            return
            
        self.screenshot_status.config(text="正在截图...", foreground="blue")
        self.root.update()
        
        try:
            self.root.withdraw()
            time.sleep(0.3)
            
            screenshot = ImageGrab.grab()
            
            timestamp = int(time.time())
            output_path = os.path.join(self.output_dir, f"screenshot_{timestamp}.png")
            screenshot.save(output_path)
            
            self.screenshot_status.config(text=f"已保存: {os.path.basename(output_path)}", 
                                        foreground="green")
            messagebox.showinfo("成功", f"截图已保存:\n{output_path}")
            self.root.deiconify()
            
        except Exception as e:
            self.screenshot_status.config(text=f"失败: {str(e)}", foreground="red")
            self.root.deiconify()
            
    def screenshot_window(self):
        """窗口截图（开发中）"""
        messagebox.showinfo("提示", "窗口截图功能开发中...\n\n请使用区域截图功能")
        
    def update_fps_label(self, value):
        """更新FPS标签"""
        fps = int(float(value))
        self.fps_label.config(text=f"{fps} FPS")
        
    def toggle_record(self):
        """切换录制状态"""
        if not self.is_recording:
            self.start_record()
        else:
            self.stop_record()
            
    def start_record(self):
        """开始录制"""
        ffmpeg_path = get_ffmpeg_path()
        if not os.path.exists(ffmpeg_path) and ffmpeg_path == "ffmpeg":
            messagebox.showerror("错误", "ffmpeg.exe 未找到！\n请将ffmpeg.exe放在程序目录")
            return
        
        self.is_recording = True
        self.record_btn.config(text="停止录制")
        self.record_status.config(text="录制中...", foreground="blue")
        
        # 生成输出文件名
        timestamp = int(time.time())
        output_format = self.record_format.get()
        
        if output_format == "gif":
            # GIF: 先录MKV临时文件（流式容器，中断也能正常读取），然后转GIF
            self.record_temp_file = os.path.join(tempfile.gettempdir(), f"record_temp_{timestamp}.mkv")
            self.record_output = os.path.join(self.output_dir, f"record_{timestamp}.gif")
        else:
            # MP4: 直接输出
            self.record_output = os.path.join(self.output_dir, f"record_{timestamp}.mp4")
            self.record_temp_file = self.record_output
        
        # 在线程中开始录制
        self.record_thread = threading.Thread(target=self.do_record)
        self.record_thread.daemon = True
        self.record_thread.start()
        
        # 启动计时器
        self.record_start_time = time.time()
        self.update_timer()
        
    def do_record(self):
        """执行录制（在线程中）"""
        try:
            ffmpeg_path = get_ffmpeg_path()
            fps = self.fps_var.get()

            # 构建ffmpeg命令
            # 使用 -movflags +faststart 让moov atom尽量靠前，同时确保中断时文件可用性更好
            cmd = [
                ffmpeg_path,
                "-f", "gdigrab",
                "-framerate", str(fps),
                "-draw_mouse", "1",
                "-i", "desktop",
                "-c:v", "libx264",
                "-preset", "ultrafast",
                "-pix_fmt", "yuv420p",
                "-movflags", "+faststart",
                "-y",
                self.record_temp_file
            ]

            print(f"录制命令: {' '.join(cmd)}")

            # 启动ffmpeg进程（Windows下隐藏控制台窗口）
            startupinfo = None
            if sys.platform == "win32":
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                startupinfo.wShowWindow = 0  # SW_HIDE

            self.record_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                stdin=subprocess.PIPE,
                startupinfo=startupinfo
            )

            # 等待进程结束（录制过程中阻塞在这里）
            self.record_process.wait()

        except Exception as e:
            print(f"录制错误: {e}")
            self.root.after(0, lambda: self.record_status.config(
                text=f"录制失败: {str(e)}", foreground="red"))
            
    def stop_record(self):
        """停止录制"""
        self.is_recording = False

        # 发送q键给ffmpeg以优雅地停止，并关闭stdin
        if self.record_process and self.record_process.poll() is None:
            try:
                self.record_process.stdin.write(b'q')
                self.record_process.stdin.flush()
                self.record_process.stdin.close()
            except Exception as e:
                print(f"发送停止信号失败: {e}")

            # 给ffmpeg足够时间完成moov atom写入（MP4文件头在末尾）
            try:
                self.record_process.wait(timeout=12)
            except subprocess.TimeoutExpired:
                print("ffmpeg未在12秒内退出，尝试terminate")
                self.record_process.terminate()
                try:
                    self.record_process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    print("ffmpeg未在5秒内终止，强制kill")
                    self.record_process.kill()
                    self.record_process.wait()

        self.record_btn.config(text="开始录制")
        self.record_status.config(text="处理中...", foreground="blue")
        self.timer_label.config(text="")
        self.root.update()

        # 检查输出格式
        output_format = self.record_format.get()

        if output_format == "gif":
            # 检查临时MP4文件是否有效
            if not os.path.exists(self.record_temp_file):
                self.record_status.config(text="录制失败：临时文件未生成", foreground="red")
                messagebox.showerror("错误", "录制失败：临时文件未生成")
                return

            file_size = os.path.getsize(self.record_temp_file)
            if file_size < 1024:
                self.record_status.config(text="录制失败：文件过小", foreground="red")
                messagebox.showerror("错误", f"录制失败：临时文件仅 {file_size} 字节")
                try:
                    os.remove(self.record_temp_file)
                except:
                    pass
                return

            # 需要转换为GIF
            self.record_status.config(text="正在转换为GIF...", foreground="blue")
            self.root.update()
            self.convert_to_gif(self.record_temp_file, self.record_output)

        elif os.path.exists(self.record_output):
            file_size = os.path.getsize(self.record_output)
            if file_size < 1024:
                self.record_status.config(text="录制失败：文件过小", foreground="red")
                messagebox.showerror("错误", f"录制失败：输出文件仅 {file_size} 字节")
                return
            self.record_status.config(text="录制完成", foreground="green")
            messagebox.showinfo("成功", f"录制完成!\n文件已保存:\n{self.record_output}")
        else:
            self.record_status.config(text="录制可能失败", foreground="red")
            messagebox.showwarning("警告", "输出文件未找到，录制可能失败")
            
    def convert_to_gif(self, input_file, output_file):
        """将视频转换为GIF"""
        try:
            ffmpeg_path = get_ffmpeg_path()
            
            # GIF参数
            gif_fps = self.gif_fps.get()
            resolution = self.gif_resolution.get()
            
            # 构建scale参数
            if resolution == "480":
                scale = "480:-1"
            elif resolution == "720":
                scale = "720:-1"
            elif resolution == "1080":
                scale = "1080:-1"
            else:
                scale = "-1:-1"  # 原始分辨率
            
            cmd = [
                ffmpeg_path,
                "-i", input_file,
                "-vf", f"fps={gif_fps},scale={scale}:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=128[p];[s1][p]paletteuse",
                "-loop", "0",
                "-y",
                output_file
            ]
            
            print(f"GIF转换命令: {' '.join(cmd)}")
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            # 清理临时MP4文件
            try:
                if os.path.exists(input_file):
                    os.remove(input_file)
            except:
                pass
            
            if result.returncode == 0 and os.path.exists(output_file):
                self.record_status.config(text="GIF录制完成", foreground="green")
                messagebox.showinfo("成功", f"GIF录制完成!\n文件已保存:\n{output_file}")
            else:
                error_msg = parse_ffmpeg_error(result.stderr)
                self.record_status.config(text="GIF转换失败", foreground="red")
                messagebox.showerror("错误", f"GIF转换失败:\n{error_msg}")
                
        except Exception as e:
            self.record_status.config(text="GIF转换失败", foreground="red")
            messagebox.showerror("错误", f"GIF转换失败:\n{str(e)}")
            
    def update_timer(self):
        """更新录制计时器"""
        if self.is_recording:
            elapsed = int(time.time() - self.record_start_time)
            minutes = elapsed // 60
            seconds = elapsed % 60
            timer_text = f"{minutes:02d}:{seconds:02d}"
            self.timer_label.config(text=timer_text)
            self.root.after(1000, self.update_timer)
            
    def select_output_dir(self):
        """选择输出目录"""
        directory = filedialog.askdirectory(initialdir=self.output_dir)
        if directory:
            self.output_dir = directory
            self.output_dir_var.set(directory)
            
    def save_settings_clicked(self):
        """保存设置"""
        self.output_dir = self.output_dir_var.get()
        self.save_settings()
        messagebox.showinfo("成功", "设置已保存!")
        

def main():
    root = tk.Tk()
    app = ScreenToGIFApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
