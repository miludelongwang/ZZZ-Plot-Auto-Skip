"""
绝区零自动跳过  v1.8  选择对话点击版
小键盘 / 开始/继续  * 显示/隐藏窗口  - 退出  + 启用/关闭FW
F 开始/继续运行  W 暂停运行（可通过+键启用/关闭）

cd C:/Users/Lenovo/Desktop/脚本/ZZZ自动过剧情
>> pyinstaller ZZZSKIP.spec脚本
"""
import ctypes
import time
import threading
import os
import sys
import queue
import cv2
import numpy as np
import pyautogui
import tkinter as tk
from tkinter import ttk

sys.path.insert(0, os.path.dirname(__file__))  # 上级目录
from author_sign import inject_sign

def resource_path(relative_path):
    """获取资源绝对路径"""
    try:
        # PyInstaller 打包后
        base_path = sys._MEIPASS
    except Exception:
        # 开发环境，使用脚本所在目录
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

ASSETS_DIR = resource_path("assets")

try:
    import pygetwindow as gw
    HAS_GW = True
except ImportError:
    HAS_GW = False

try:
    from pynput.keyboard import Key, Listener, KeyCode
except ImportError:
    print("请安装 pynput：pip install pynput")
    sys.exit(1)

# ==================== 配置 ====================

# 菜单序列点击
MENU_REGION = (1610, 110, 100, 46)
MENU_THRESHOLD = 0.9
MENU_TEMPLATE = "menu.png"
MENU_POST_CLICK_SLEEP = 0.1

# 跳过按钮点击
SKIP_REGION = (1684, 32, 149, 148)
CONFIRM_REGION = (1047, 629, 168, 200)
MATCH_THRESHOLD = 0.9
LOOP_DELAY = 0.5
POST_CLICK_SLEEP = 1.5
CONFIRM_RETRY_MAX = 10
CONFIRM_RETRY_INTERVAL = 0.2
SKIP_CONFIRM_DELAY = 0.2

# 选择对话选项
CHOOSE_REGION = (1426, 493, 59, 328)    # 选项按钮检测区域
CHOOSE_TEMPLATE = "choose_option.png"    # 选项按钮图标（非活动状态）
# ★ 高亮图标模板（文件名列表）
ACTIVITY_TEMPLATES = [
    "activity.png",
    "battle1.png",
    "battle2.png",
    "event.png",
    "leave.png",
    "sleep.png",
]
CHOOSE_THRESHOLD = 0.9
CHOOSE_CLICK_DELAY = 0.3

# 独立确认按钮（选项场景之外）
STANDALONE_CONFIRM_REGION = (937, 590, 250, 278)
STANDALONE_CONFIRM_THRESHOLD = 0.75

# 私信检测
MESSAGE_REGION = (790, 323, 60, 570)
MESSAGE_TEMPLATE = "message.png"
MESSAGE_THRESHOLD = 0.9
MESSAGE_CLICK_OFFSET = (75, 75)  # 点击坐标偏移
MESSAGE_CLICK_DELAY = 0.3
MESSAGE_POST_CLICK_SLEEP = 1.0

#开始邀约同行
Start_inviting_REGION = (1052, 734, 170, 65)
Start_inviting_TEMPLATE = "start_inviting.png"
Start_inviting_THRESHOLD = 0.9
Start_inviting_CLICK_DELAY = 0.3
Start_inviting_POST_CLICK_SLEEP = 1.0

# 关闭信息按钮
CLOSE_INFO_REGION = (1471, 153, 89, 64)
CLOSE_INFO_TEMPLATE = "close_info.png"
CLOSE_INFO_THRESHOLD = 0.9
CLOSE_INFO_CLICK_DELAY = 0.2
CLOSE_INFO_POST_CLICK_SLEEP = 0.5

# GOTO 按钮（快速移动）
GOTO_REGION = (1707, 877, 97, 47)
GOTO_TEMPLATE = "goto.png"
GOTO_THRESHOLD = 0.8          # 可自行调整
GOTO_CLICK_DELAY = 0.1
GOTO_POST_CLICK_SLEEP = 0.5   # 点击后等待时间

# 对话自动点击继续
DIALOG_REGION = (925, 522, 90, 399)
DIALOG_REGION_2 = (1458, 968, 53, 46)
DIALOG_CLICK = (1040, 744)
DIALOG_TEMPLATE = "dialog_1.png"
DIALOG_TEMPLATE_2 = "dialog_2.png" 
DIALOG_THRESHOLD = 0.75
DIALOG_CLICK_DELAY = 0.3

# =============================================

class LogWindow:
    def __init__(self, log_queue):
        self.log_queue = log_queue
        self.root = tk.Tk()
        self.root.title("ZZZ剧情跳过小助手")
        self.root.overrideredirect(True)
        self.root.attributes('-topmost', True)
        self.root.attributes('-alpha', 0.8)
        self.root.configure(bg='#1a1a1a')
        
        # ===== 创建标题栏用于拖动 =====
        self._drag_data = {"x": 0, "y": 0}
        
        # 第一行：标题和操作说明
        self.row1 = tk.Frame(self.root, bg='#1a1a1a')
        self.row1.pack(fill='x', side='top', padx=6, pady=(6, 2))
        
        self.title_label = tk.Label(self.row1, 
                                    text='ZZZSKIP | /:开始/继续/暂停 *:显/隐窗口 -:退出',
                                    fg='#0078D4', bg='#1a1a1a', font=('微软雅黑', 9))
        self.title_label.pack(side='left')
        
        # 关闭按钮
        self.close_btn = tk.Label(self.row1, text='✕', fg='#888888', bg='#1a1a1a',
                                  font=('Arial', 12, 'bold'), cursor='hand2')
        self.close_btn.pack(side='right')
        self.close_btn.bind('<Button-1>', lambda e: self._on_close())
        self.close_btn.bind('<Enter>', lambda e: self.close_btn.configure(fg='#ff4444'))
        self.close_btn.bind('<Leave>', lambda e: self.close_btn.configure(fg='#888888'))
        
        # 第二行：左侧点击信息，右侧状态栏
        self.row2 = tk.Frame(self.root, bg='#1a1a1a')
        self.row2.pack(fill='x', side='top', padx=6, pady=(2, 6))
        
        # 左侧点击信息
        self.info_text = tk.Text(self.row2, fg='lime', bg='#2a2a2a', font=('Consolas', 10),
                                 width=16, height=1, state='disabled', wrap='none')
        self.info_text.pack(side='left', fill='x', expand=True)
        
        # 右侧状态栏容器
        self.status_frame = tk.Frame(self.row2, bg='#1a1a1a')
        self.status_frame.pack(side='right')
        
        # 运行状态栏
        self.status_label = tk.Label(self.status_frame, text='未开始', fg='#888888', bg='#2a2a2a',
                                     font=('微软雅黑', 10, 'bold'), width=6, anchor='center')
        self.status_label.pack(side='right', padx=(3, 0))
        
        # 绑定拖动事件到整个窗口
        self.root.bind("<Button-1>", self._start_drag)
        self.root.bind("<B1-Motion>", self._do_drag)
        self.row1.bind("<Button-1>", self._start_drag)
        self.row1.bind("<B1-Motion>", self._do_drag)
        self.row2.bind("<Button-1>", self._start_drag)
        self.row2.bind("<B1-Motion>", self._do_drag)
        
        self.root.geometry('+10+300')
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        
        inject_sign(self.root)
        
        # 窗口显示状态标志
        self.visible = True
        
        # 设置初始状态
        self.set_status("未开始", '#888888')
        
        # ===== 定义 _log 和 _poll 方法 =====
        def _log(msg):
            self.info_text.config(state='normal')
            self.info_text.delete(1.0, tk.END)
            self.info_text.insert(tk.END, msg)
            self.info_text.config(state='disabled')
        
        def _poll():
            global exit_flag
            while not self.log_queue.empty():
                msg = self.log_queue.get_nowait()
                # 检查是否是状态更新消息
                if msg.startswith("__STATUS__:"):
                    status_text, color = msg.split(":", 2)[1:]
                    self.set_status(status_text, color)
                else:
                    _log(msg)
            if exit_flag:
                self._on_close()
            else:
                self.root.after(100, _poll)
        
        # 将方法绑定到实例
        self._log = _log
        self._poll = _poll
        # ===========================
        
        # 现在可以安全调用 _log
        self._log("就绪")
        
        # 启动轮询
        self._poll()
    
    def _start_drag(self, event):
        self._drag_data["x"] = event.x_root
        self._drag_data["y"] = event.y_root
    
    def _do_drag(self, event):
        deltax = event.x_root - self._drag_data["x"]
        deltay = event.y_root - self._drag_data["y"]
        x = self.root.winfo_x() + deltax
        y = self.root.winfo_y() + deltay
        self.root.geometry(f"+{x}+{y}")
        self._drag_data["x"] = event.x_root
        self._drag_data["y"] = event.y_root

    def set_status(self, text, color='#888888'):
        """设置运行状态栏文本和颜色"""
        self.status_label.config(text=text, fg=color)

    def _on_close(self):
        global exit_flag, stop_event
        exit_flag = True
        stop_event.set()
        try:
            self.root.destroy()
        except:
            pass

    def toggle_visibility(self):
        """切换窗口显示/隐藏"""
        if self.visible:
            self.root.withdraw()
            self.visible = False
        else:
            self.root.deiconify()
            self.visible = True

def load_template(name):
    """支持中文路径"""
    path = os.path.join(ASSETS_DIR, name)
    if not os.path.exists(path):
        return None
    try:
        img_array = np.fromfile(path, dtype=np.uint8)
        return cv2.imdecode(img_array, cv2.IMREAD_COLOR)
    except:
        return None

def detect_template(screenshot, template, region, threshold):
    """纯检测，返回 (center_x, center_y, confidence) 或 None"""
    x, y, w, h = region
    roi = screenshot[y:y+h, x:x+w]
    if roi.shape[0] < template.shape[0] or roi.shape[1] < template.shape[1]:
        return None
    res = cv2.matchTemplate(roi, template, cv2.TM_CCOEFF_NORMED)
    _, max_val, _, max_loc = cv2.minMaxLoc(res)
    if max_val >= threshold:
        center_x = x + max_loc[0] + template.shape[1] // 2
        center_y = y + max_loc[1] + template.shape[0] // 2
        return (center_x, center_y, max_val)
    return None

def win32_click(x, y):
    """使用 Windows API 模拟鼠标左键点击（绕过部分游戏拦截）"""
    # 强制转换为 int，解决 numpy.int64 / float 等类型不被 ctypes 接受的问题
    x = int(x)
    y = int(y)
    ctypes.windll.user32.SetCursorPos(x, y)
    ctypes.windll.user32.mouse_event(0x0002, 0, 0, 0, 0)   # 按下
    time.sleep(0.05)
    ctypes.windll.user32.mouse_event(0x0004, 0, 0, 0, 0)   # 释放

def match_and_click(screenshot, template, region, threshold=MATCH_THRESHOLD,
                    click_delay=0.0, click_after_delay=0.1,
                    button_name="", stop_event=None, log_queue=None,
                    custom_click_pos=None):
    """
    检测 → 等待 click_delay 秒 → 点击 (默认模板中心，可自定义) → 等待 click_after_delay 秒 → 返回
    """
    x, y, w, h = region
    roi = screenshot[y:y+h, x:x+w]
    if roi.shape[0] < template.shape[0] or roi.shape[1] < template.shape[1]:
        return False

    res = cv2.matchTemplate(roi, template, cv2.TM_CCOEFF_NORMED)
    _, max_val, _, max_loc = cv2.minMaxLoc(res)
    if max_val < threshold:
        return False

    if custom_click_pos:
        click_x, click_y = custom_click_pos
    else:
        click_x = x + max_loc[0] + template.shape[1] // 2
        click_y = y + max_loc[1] + template.shape[0] // 2

    if log_queue:
        log_queue.put(f"{button_name}")

    if click_delay > 0 and stop_event and stop_event.wait(click_delay):
        return False

    # ===== 关键修改：改用 win32_click 替代 pyautogui.click =====
    try:
        win32_click(click_x, click_y)   # 新点击方法
    except Exception as e:
        if log_queue:
            log_queue.put(f"⚠ {button_name}: win32_click 失败 - {e}")
        return False

    if click_after_delay > 0 and stop_event and stop_event.wait(click_after_delay):
        return False

    return True

def get_window_region():
    if not HAS_GW:
        return 0, 0
    targets = ['绝区零', 'Zenless Zone Zero', 'ZZZ']
    for t in targets:
        wins = gw.getWindowsWithTitle(t)
        if wins:
            win = wins[0]
            try:
                if win.isMinimized:
                    win.restore()
                win.activate()
                time.sleep(0.3)
                return win.left, win.top
            except:
                continue
    return 0, 0

def skip_loop(stop_event, log_queue):
    def log(msg):
        if log_queue:
            log_queue.put(msg)

    log("加载模板...")
    skip_templ = load_template("skip.png")
    confirm_templ = load_template("confirm.png")
    dialog_templ = load_template(DIALOG_TEMPLATE)
    dialog_templ_2 = load_template(DIALOG_TEMPLATE_2)
    menu_templ = load_template(MENU_TEMPLATE)
    choose_templ = load_template(CHOOSE_TEMPLATE)
    activity_templs = []
    message_templ = load_template(MESSAGE_TEMPLATE)
    start_inviting_templ = load_template(Start_inviting_TEMPLATE)
    close_info_templ = load_template(CLOSE_INFO_TEMPLATE)
    
    goto_templ = load_template(GOTO_TEMPLATE)
    if goto_templ is None:
        log(f"⚠ 未找到 assets/{GOTO_TEMPLATE}")
    
    if start_inviting_templ is None:
        log(f"⚠ 未找到 assets/{Start_inviting_TEMPLATE}")
    
    if close_info_templ is None:
        log(f"⚠ 未找到 assets/{CLOSE_INFO_TEMPLATE}")
    if skip_templ is None:
        log("❌ 未找到 assets/skip.png")
        return
    if confirm_templ is None:
        log("⚠ 未找到 assets/confirm.png")
    if dialog_templ is None:
        log(f"⚠ 未找到 assets/{DIALOG_TEMPLATE}")
    if menu_templ is None:
        log(f"⚠ 未找到 assets/{MENU_TEMPLATE}")    
    if choose_templ is None:
        log(f"⚠ 未找到 assets/{CHOOSE_TEMPLATE}")
    for tname in ACTIVITY_TEMPLATES:
        templ = load_template(tname)
        if templ is not None:
            activity_templs.append(templ)
        else:
            log(f"⚠ 未找到 assets/{tname}")
    if len(activity_templs) == 0:
        log("⚠ 未找到任何活动图标模板")
    if message_templ is None:
        log(f"⚠ 未找到 assets/{MESSAGE_TEMPLATE}")
    
    off_x, off_y = get_window_region()
    skip_region = (SKIP_REGION[0] + off_x, SKIP_REGION[1] + off_y,
                   SKIP_REGION[2], SKIP_REGION[3])
    confirm_region = (CONFIRM_REGION[0] + off_x, CONFIRM_REGION[1] + off_y,
                      CONFIRM_REGION[2], CONFIRM_REGION[3])
    dialog_region = (DIALOG_REGION[0] + off_x, DIALOG_REGION[1] + off_y,
                    DIALOG_REGION[2], DIALOG_REGION[3])
    dialog_region_2 = (DIALOG_REGION_2[0] + off_x, DIALOG_REGION_2[1] + off_y,
                    DIALOG_REGION_2[2], DIALOG_REGION_2[3])
    dialog_click = (DIALOG_CLICK[0] + off_x, DIALOG_CLICK[1] + off_y)
    menu_region = (MENU_REGION[0] + off_x, MENU_REGION[1] + off_y,
                   MENU_REGION[2], MENU_REGION[3])
    choose_region = (CHOOSE_REGION[0] + off_x, CHOOSE_REGION[1] + off_y,
                 CHOOSE_REGION[2], CHOOSE_REGION[3])
    message_region = (MESSAGE_REGION[0] + off_x, MESSAGE_REGION[1] + off_y,
                      MESSAGE_REGION[2], MESSAGE_REGION[3])
    start_inviting_region = (Start_inviting_REGION[0] + off_x, Start_inviting_REGION[1] + off_y,
                            Start_inviting_REGION[2], Start_inviting_REGION[3])
    close_info_region = (CLOSE_INFO_REGION[0] + off_x, CLOSE_INFO_REGION[1] + off_y,
                         CLOSE_INFO_REGION[2], CLOSE_INFO_REGION[3])
    goto_region = (GOTO_REGION[0] + off_x, GOTO_REGION[1] + off_y,
                   GOTO_REGION[2], GOTO_REGION[3])
    
    log(f"窗口偏移 ({off_x}, {off_y})")
    log(f" ▶ 开始监控")
    # 更新状态为运行中
    log_queue.put("__STATUS__:运行中:#00ff00")

    while not stop_event.is_set():
        img = pyautogui.screenshot()
        frame = np.array(img)
        frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

        # 1. 优先：菜单按钮
        if menu_templ is not None:
            if match_and_click(frame, menu_templ, menu_region,
                               threshold=MENU_THRESHOLD,
                               click_delay=0.1,
                               click_after_delay=MENU_POST_CLICK_SLEEP,
                               button_name="菜单",
                               stop_event=stop_event, log_queue=log_queue):
                continue

        # 2. 跳过按钮
        if match_and_click(frame, skip_templ, skip_region,
                           click_delay=0.3, click_after_delay=0.5,
                           button_name="点击跳过", stop_event=stop_event, log_queue=log_queue):
            if stop_event.wait(SKIP_CONFIRM_DELAY):
                continue
            img2 = pyautogui.screenshot()
            frame2 = np.array(img2)
            frame2 = cv2.cvtColor(frame2, cv2.COLOR_RGB2BGR)
            if match_and_click(frame2, confirm_templ, confirm_region,
                               click_delay=0.1, click_after_delay=0.5,
                               button_name="点击确认", stop_event=stop_event, log_queue=log_queue):
                stop_event.wait(POST_CLICK_SLEEP)

            extra_click_x = max(50, min(1100 + off_x, 1900))
            extra_click_y = max(50, min(900 + off_y, 1060))
            win32_click(extra_click_x, extra_click_y)
#            log_queue.put("跳过按钮后额外点击")
        
        # 3. 独立确认按钮
        if confirm_templ is not None:
            standalone_confirm_region = (STANDALONE_CONFIRM_REGION[0] + off_x,
                                         STANDALONE_CONFIRM_REGION[1] + off_y,
                                         STANDALONE_CONFIRM_REGION[2],
                                         STANDALONE_CONFIRM_REGION[3])
            if match_and_click(frame, confirm_templ, standalone_confirm_region,
                               threshold=STANDALONE_CONFIRM_THRESHOLD,
                               click_delay=0.1, click_after_delay=0.5,
                               button_name="独立确认", stop_event=stop_event, log_queue=log_queue):
                stop_event.wait(POST_CLICK_SLEEP)
                continue
        
        # 3. 选择对话选项（重构版）
        if choose_templ is not None:
            # 先用模板匹配找所有选项按钮
            x, y, w, h = choose_region
            roi = frame[y:y+h, x:x+w]
            
            if roi.shape[0] >= choose_templ.shape[0] and roi.shape[1] >= choose_templ.shape[1]:
                res = cv2.matchTemplate(roi, choose_templ, cv2.TM_CCOEFF_NORMED)
                locations = np.where(res >= CHOOSE_THRESHOLD)
                
                # 去重（相近的匹配点合并）
                option_centers = []
                used = set()
                for pt in zip(*locations[::-1]):
                    center_x = pt[0] + choose_templ.shape[1] // 2
                    center_y = pt[1] + choose_templ.shape[0] // 2
                    # 简单去重：相近的点只保留一个
                    grid_x = center_x // 20
                    grid_y = center_y // 20
                    if (grid_x, grid_y) not in used:
                        used.add((grid_x, grid_y))
                        option_centers.append((center_x, center_y, res[pt[1], pt[0]]))
                
                option_count = len(option_centers)
                
                if option_count > 0:
                    log(f"检测到 {option_count} 个选项按钮")
                    stop_event.wait(0.2)
                    # 尝试找活动/高亮选项
                    active_found = False
                    if len(activity_templs) > 0:
                        best_val = 0
                        best_cx = best_cy = 0
                        for t in activity_templs:
                            active_res = cv2.matchTemplate(roi, t, cv2.TM_CCOEFF_NORMED)
                            _, max_val, _, max_loc = cv2.minMaxLoc(active_res)
                            if max_val > best_val:
                                best_val = max_val
                                best_cx = x + max_loc[0] + t.shape[1] // 2
                                best_cy = y + max_loc[1] + t.shape[0] // 2
                        
                        if best_val >= CHOOSE_THRESHOLD:
                            active_cx = best_cx
                            active_cy = best_cy
                            active_max_val = best_val
                            log(f"特殊选项 (置信度:{active_max_val:.2f})")
                            
                            try:
                                win32_click(active_cx, active_cy)   # ★ 替换
                                active_found = True
                            except Exception as e:
                                log(f"⚠ 活动选项点击失败: {e}")
                                active_found = False
                            if active_found:
                                stop_event.wait(1)
                    
                    # 如果没有活动选项，点击Y坐标最大的选项（最下面那个）
                    if not active_found:
                        if option_centers:
                            bottom_option = min(option_centers, key=lambda opt: opt[1])
                            bx, by, bconf = bottom_option
                            bx_abs = x + bx
                            by_abs = y + by
                            log(f"最后选项 (置信度:{bconf:.2f})")
                            
                            try:
                                win32_click(bx_abs, by_abs)        # ★ 替换
                            except Exception as e:
                                log(f"⚠ 最上方选项点击失败: {e}")
                            stop_event.wait(0.2)
                    continue       
        
        # 6. 普通对话点击
        dialog_clicked = False
        dialog_detected_region = None  # 记录哪个区域匹配到了
        if dialog_templ is not None:
            if detect_template(frame, dialog_templ, dialog_region, DIALOG_THRESHOLD):
                dialog_detected_region = "dialog_1"
        if not dialog_detected_region and dialog_templ_2 is not None:
            if detect_template(frame, dialog_templ_2, dialog_region_2, DIALOG_THRESHOLD):
                dialog_detected_region = "dialog_2"
        
        if dialog_detected_region:
            # 连点10次固定位置
            click_x, click_y = dialog_click
            if log_queue:
                log_queue.put("普通对话")
            for i in range(10):
                if stop_event.is_set():
                    break
                try:
                    win32_click(click_x, click_y)          # ★ 替换
                except Exception as e:
                    if log_queue:
                        log_queue.put(f"⚠ 对话连点失败: {e}")
                    break
                # 每次点击间隔 0.01 秒
                if stop_event.wait(0.01):
                    break
            dialog_clicked = True
 
        # 4. 私信检测
        if message_templ is not None:
            x, y, w, h = message_region
            roi = frame[y:y+h, x:x+w]
            if roi.shape[0] >= message_templ.shape[0] and roi.shape[1] >= message_templ.shape[1]:
                res = cv2.matchTemplate(roi, message_templ, cv2.TM_CCOEFF_NORMED)
                _, max_val, _, max_loc = cv2.minMaxLoc(res)
                if max_val >= MESSAGE_THRESHOLD:
                    match_x = x + max_loc[0]
                    match_y = y + max_loc[1]
                    click_x = match_x + MESSAGE_CLICK_OFFSET[0]
                    click_y = match_y + MESSAGE_CLICK_OFFSET[1]
                    
                    if log_queue:
                        log_queue.put("私信")
                    
                    if stop_event.wait(MESSAGE_CLICK_DELAY):
                        continue
                    
                    try:
                        win32_click(click_x, click_y)      # ★ 替换
                    except Exception as e:
                        if log_queue:
                            log_queue.put(f"⚠ 私信点击失败: {e}")
                    
                    stop_event.wait(MESSAGE_POST_CLICK_SLEEP)
                    continue
        
        # 7. 开始邀约同行
        if start_inviting_templ is not None:
            if match_and_click(frame, start_inviting_templ, start_inviting_region,
                               threshold=Start_inviting_THRESHOLD,
                               click_delay=Start_inviting_CLICK_DELAY,
                               click_after_delay=Start_inviting_POST_CLICK_SLEEP,
                               button_name="开始邀约同行", stop_event=stop_event, log_queue=log_queue):
                continue
        
        # 5. 关闭信息按钮
        """ if close_info_templ is not None:
            if match_and_click(frame, close_info_templ, close_info_region,
                               threshold=CLOSE_INFO_THRESHOLD,
                               click_delay=CLOSE_INFO_CLICK_DELAY,
                               click_after_delay=CLOSE_INFO_POST_CLICK_SLEEP,
                               button_name="关闭信息", stop_event=stop_event, log_queue=log_queue):
                continue """
        
        # 6. 最高优先：GOTO 按钮（出现时立即点击，跳过其他检测）
        if goto_templ is not None:
            if match_and_click(frame, goto_templ, goto_region,
                            threshold=GOTO_THRESHOLD,
                            click_delay=GOTO_CLICK_DELAY,
                            click_after_delay=GOTO_POST_CLICK_SLEEP,
                            button_name="快速前往",
                            stop_event=stop_event, log_queue=log_queue):
                continue
            
        if not dialog_clicked:
            stop_event.wait(LOOP_DELAY)

    log("⏸ 监控已暂停")
    log_queue.put("__STATUS__:已暂停:#ffff00")

# ---------- 全局状态机 ----------
running = False
exit_flag = False
lock = threading.Lock()
stop_event = threading.Event()
worker_thread = None

def on_press(key):
    global running, exit_flag, worker_thread
    log_queue = getattr(on_press, 'log_queue', None)
    root = getattr(on_press, 'root', None)
    log_win = getattr(on_press, 'log_win', None)
    
    try:
        # 检查是否是特定按键
         if hasattr(key, 'char'):
            if key.char == '/':  # 小键盘 / 开始/暂停
                with lock:
                    if not running:
                        running = True
                        stop_event.clear()
                        if log_queue:
                            log_queue.put("▶ 启动")
                            log_queue.put("__STATUS__:运行中:#00ff00")
                        worker_thread = threading.Thread(
                            target=skip_loop, args=(stop_event, log_queue), daemon=True)
                        worker_thread.start()
                    else:
                        stop_event.set()
                        if worker_thread and worker_thread.is_alive():
                            worker_thread.join(timeout=1)
                        running = False
                        if log_queue:
                            log_queue.put("⏸ 暂停")
                            log_queue.put("__STATUS__:已暂停:#ffff00")
            elif key.char == '*':  # 小键盘 * 显示/隐藏窗口
                if log_win:
                    log_win.toggle_visibility()
            elif key.char == '-':  # 小键盘 - 退出
                if log_queue:
                    log_queue.put("退出")
                exit_flag = True
                stop_event.set()
                if root:
                    root.after(0, root.destroy)
                return False
    
    except Exception as e:
        pass

def start_listener(log_queue, root, log_win):
    on_press.log_queue = log_queue
    on_press.root = root
    on_press.log_win = log_win
    listener = Listener(on_press=on_press)
    listener.start()
    return listener

# ---------- 入口 ----------
if __name__ == "__main__":
    if not os.path.exists(ASSETS_DIR):
        os.makedirs(ASSETS_DIR)
        print(f"已创建 {ASSETS_DIR}，请放入 skip.png、confirm.png、{DIALOG_TEMPLATE}、{MENU_TEMPLATE}、{CHOOSE_TEMPLATE}")

    log_queue = queue.Queue()
    log_win = LogWindow(log_queue)
    get_window_region()
    listener = start_listener(log_queue, log_win.root, log_win)

    try:
        log_win.root.mainloop()
    finally:
        listener.stop()
        cv2.destroyAllWindows()
        sys.exit(0)