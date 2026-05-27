#!/usr/bin/env python3
"""
区域选择工具 - 用于截图前选择区域
"""

import tkinter as tk
from PIL import ImageGrab
import os
import time

class RegionSelector:
    """区域选择器"""
    
    def __init__(self, callback=None):
        self.callback = callback
        self.start_x = None
        self.start_y = None
        self.current_x = None
        self.current_y = None
        self.rect_id = None
        self.selected_region = None
        
    def select_region(self):
        """显示选择界面，返回选择的区域 (left, top, right, bottom)"""
        self.root = tk.Tk()
        self.root.attributes('-fullscreen', True)
        self.root.attributes('-alpha', 0.3)  # 半透明
        self.root.attributes('-topmost', True)
        self.root.config(bg='gray')
        
        # 创建画布
        self.canvas = tk.Canvas(self.root, bg='gray', highlightthickness=0)
        self.canvas.pack(fill='both', expand=True)
        
        # 绑定鼠标事件
        self.canvas.bind('<Button-1>', self.on_mouse_down)
        self.canvas.bind('<B1-Motion>', self.on_mouse_drag)
        self.canvas.bind('<ButtonRelease-1>', self.on_mouse_up)
        self.canvas.bind('<Escape>', self.on_escape)
        
        # 提示文字
        self.canvas.create_text(
            self.root.winfo_screenwidth() // 2, 50,
            text="拖拽鼠标选择区域 | 按ESC取消",
            font=("Arial", 20),
            fill="white"
        )
        
        self.root.focus_set()
        self.root.mainloop()
        
        return self.selected_region
        
    def on_mouse_down(self, event):
        """鼠标按下"""
        self.start_x = event.x
        self.start_y = event.y
        
        # 创建矩形
        self.rect_id = self.canvas.create_rectangle(
            self.start_x, self.start_y,
            self.start_x, self.start_y,
            outline='red', width=3, fill='white'
        )
        
    def on_mouse_drag(self, event):
        """鼠标拖拽"""
        self.current_x = event.x
        self.current_y = event.y
        
        # 更新矩形
        if self.rect_id:
            self.canvas.coords(
                self.rect_id,
                min(self.start_x, self.current_x),
                min(self.start_y, self.current_y),
                max(self.start_x, self.current_x),
                max(self.start_y, self.current_y)
            )
            
    def on_mouse_up(self, event):
        """鼠标释放"""
        if self.start_x is not None and self.start_y is not None:
            # 计算区域
            left = min(self.start_x, event.x)
            top = min(self.start_y, event.y)
            right = max(self.start_x, event.x)
            bottom = max(self.start_y, event.y)
            
            # 确保区域足够大
            if (right - left) > 10 and (bottom - top) > 10:
                self.selected_region = (left, top, right, bottom)
                print(f"选择区域: {self.selected_region}")
            else:
                print("区域太小，已取消")
                
        self.root.quit()
        self.root.destroy()
        
        # 回调
        if self.callback and self.selected_region:
            self.callback(self.selected_region)
            
    def on_escape(self, event):
        """按ESC取消"""
        print("取消选择")
        self.selected_region = None
        self.root.quit()
        self.root.destroy()
        
        if self.callback:
            self.callback(None)


def capture_region(region):
    """捕获指定区域的截图"""
    if not region:
        print("未选择区域")
        return None
        
    left, top, right, bottom = region
    
    # 使用Pillow截图
    screenshot = ImageGrab.grab(bbox=(left, top, right, bottom))
    return screenshot


if __name__ == "__main__":
    # 测试代码
    print("开始区域选择...")
    
    selector = RegionSelector()
    region = selector.select_region()
    
    if region:
        print(f"选择的区域: {region}")
        screenshot = capture_region(region)
        
        if screenshot:
            # 保存截图
            output_path = f"screenshot_region_{int(time.time())}.png"
            screenshot.save(output_path)
            print(f"截图已保存: {output_path}")
    else:
        print("已取消")
