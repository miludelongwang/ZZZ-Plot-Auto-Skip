"""
作者签名模块 - 真正即插即用版
集成方法：只需 2 行代码
    from author_sign import inject_sign
    inject_sign(root_window)  # root_window 是你已有的 tk 窗口

功能：
- 隐形输入 "author" → 弹出签名窗口（居中、置顶、可拖动）
- 隐形输入 "return" → 关闭签名窗口
- 自动跟随主窗口生命周期，无需手动管理
"""

import tkinter as tk
from tkinter import font

try:
    from pynput.keyboard import Listener
except ImportError:
    Listener = None


def inject_sign(
    root,                    # 你的 tk 主窗口
    title="💗亲爱的主人💗",
    name="miludelongwang",
    message="♥今天也要开心吖♥",
    bg_color='#FFB6C1',
    alpha=0.85,
    trigger="author",
    restore="return",
    border_color='#FF1493',   # 玫瑰红
    border_width=5,
):
    """注入签名功能到已有 tk 窗口"""
    
    if Listener is None:
        print("[签名] pynput 未安装，签名功能不可用")
        return None
    
    sign_win = None
    buffer = []
    root_ref = root
    
    def _close_sign():
        nonlocal sign_win
        if sign_win:
            try:
                sign_win.destroy()
            except:
                pass
            sign_win = None
    
    def _show_sign():
        nonlocal sign_win
        _close_sign()
        
        # 先创建透明窗口用于计算内容尺寸
        temp_win = tk.Toplevel(root_ref)
        temp_win.configure(bg=bg_color)
        temp_win.resizable(False, False)
        
        # 临时添加内容来测量尺寸
        tk.Label(temp_win, text=title, font=font.Font(family="微软雅黑", size=12, weight="bold"),
                 fg="#77EAE9", bg=bg_color).pack(pady=(10, 2))
        
        name_frame = tk.Frame(temp_win, bg=bg_color)
        name_frame.pack(pady=2)
        rainbow = ['#FF0000', '#FF7F00', '#FFFF00', '#00FF00', '#0000FF', '#4B0082', '#9400D3']
        for i, ch in enumerate(name):
            tk.Label(name_frame, text=ch, font=font.Font(family="微软雅黑", size=12, weight="bold"),
                     fg=rainbow[i % 7], bg=bg_color).pack(side='left')
        
        tk.Label(temp_win, text=message, font=font.Font(family="微软雅黑", size=12, weight="bold"),
                 fg="#FF69B4", bg=bg_color).pack(pady=(2, 10))
        
        temp_win.update_idletasks()
        content_w = temp_win.winfo_width()
        content_h = temp_win.winfo_height()
        temp_win.destroy()
        
        # 计算总窗口尺寸（内容 + 边框*2）
        total_w = content_w + border_width * 2
        total_h = content_h + border_width * 2
        
        # 创建带边框的主窗口
        sign_win = tk.Toplevel(root_ref)
        sign_win.title("签名")
        sign_win.configure(bg=border_color)  # 边框色
        sign_win.resizable(False, False)
        sign_win.attributes('-alpha', alpha)
        sign_win.attributes('-topmost', True)
        sign_win.overrideredirect(True)
        
        # 内容容器（内嵌，留出边框空间）
        content_frame = tk.Frame(sign_win, bg=bg_color, width=content_w, height=content_h)
        content_frame.pack(padx=border_width, pady=border_width)
        content_frame.pack_propagate(False)  # 保持固定尺寸
        
        # 拖动（绑定到内容框架和边框）
        def start_drag(e): 
            sign_win._x, sign_win._y = e.x_root, e.y_root
        def do_drag(e):
            dx = e.x_root - sign_win._x
            dy = e.y_root - sign_win._y
            x = sign_win.winfo_x() + dx
            y = sign_win.winfo_y() + dy
            sign_win.geometry(f"+{x}+{y}")
            sign_win._x, sign_win._y = e.x_root, e.y_root
        
        content_frame.bind("<Button-1>", start_drag)
        content_frame.bind("<B1-Motion>", do_drag)
        sign_win.bind("<Button-1>", start_drag)
        sign_win.bind("<B1-Motion>", do_drag)
        sign_win.bind("<Button-3>", lambda e: _close_sign())  # 右键关闭
        
        # 在内容框架中填入实际内容
        tk.Label(content_frame, text=title, font=font.Font(family="微软雅黑", size=12, weight="bold"),
                 fg="#77EAE9", bg=bg_color).pack(pady=(10, 2))
        
        name_frame = tk.Frame(content_frame, bg=bg_color)
        name_frame.pack(pady=2)
        for i, ch in enumerate(name):
            tk.Label(name_frame, text=ch, font=font.Font(family="微软雅黑", size=12, weight="bold"),
                     fg=rainbow[i % 7], bg=bg_color).pack(side='left')
        
        tk.Label(content_frame, text=message, font=font.Font(family="微软雅黑", size=12, weight="bold"),
                 fg="#FF69B4", bg=bg_color).pack(pady=(2, 10))
        
        # 设置窗口总尺寸并居中
        sign_win.geometry(f"{total_w}x{total_h}")
        sign_win.update_idletasks()
        sw, sh = sign_win.winfo_screenwidth(), sign_win.winfo_screenheight()
        x = (sw - total_w) // 2
        y = (sh - total_h) // 2
        sign_win.geometry(f"+{x}+{y}")
    
    def on_press(key):
        nonlocal buffer
        try:
            if hasattr(key, 'char') and key.char and key.char.isprintable():
                buffer.append(key.char)
                buffer = buffer[-50:]
                text = ''.join(buffer).lower()
                if trigger in text:
                    root_ref.after(0, _show_sign)
                    buffer.clear()
                elif restore in text:
                    root_ref.after(0, _close_sign)
                    buffer.clear()
        except:
            pass
        return True
    
    listener = Listener(on_press=on_press)
    listener.start()
    
    # 窗口关闭时自动清理
    def _on_destroy():
        listener.stop()
        _close_sign()
    
    root.protocol("WM_DELETE_WINDOW", lambda: (_on_destroy(), root.destroy()))
    
    return listener


# ========== 使用示例 ==========
if __name__ == "__main__":
    root = tk.Tk()
    root.title("测试窗口")
    root.geometry("300x200")
    tk.Label(root, text="输入 author 试试").pack(expand=True)
    
    inject_sign(root, border_color='#FF1493', border_width=5)  # 玫瑰红 5px 边框
    
    root.mainloop()