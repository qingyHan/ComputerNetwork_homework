import socket     # 导入socket模块，用于网络通信
import threading  # 导入threading模块，用于多线程处理
import tkinter as tk    # 导入tkinter模块并简写为tk，用于GUI界面
from tkinter import messagebox  # 从tkinter导入messagebox，用于增强界面点击时的一些弹窗处理
from tkinter import filedialog  # 导入文件选择对话框
from tkinter.scrolledtext import ScrolledText  # 导入ScrolledText控件，用于带滚动条的文本框
from datetime import datetime  # 导入datetime模块，用于处理日期和时间
import json        # 导入json模块，用于处理JSON数据
import os          # 导入os模块，用于文件和路径操作
import base64      # 导入base64模块，用于文件内容的编码和解码
from PIL import Image, ImageTk  # 从PIL导入Image, ImageTk，用于图像处理库
import sqlite3     # 导入sqlite3模块，用于数据库操作
import sys         # 导入sys模块系统相关操作
import subprocess  # 导入subprocess模块，用于执行系统命令
import warnings    # 导入warnings模块以处理警告信息
warnings.filterwarnings("ignore", message="iCCP: known incorrect sRGB profile") # 忽略关于iCCP的警告信息
# 全局常量定义
header_length = 10  # 消息头部长度，固定长度头部
downloads_dir = "downloads"  # 聊天文件下载目录

"""
tk控件常用属性
width: 设置控件的宽度（以字符为单位或像素）
height: 设置控件的高度（以字符行数或像素）
text: 显示的文本内容
textvariable: 绑定一个 StringVar 变量，用于动态更新文本
font: 字体样式，如 ("Arial", 12, "bold")
fg / foreground: 文本颜色
bg / background: 背景颜色
padx / pady: 控件内部水平/垂直填充
bd / borderwidth: 边框宽度
relief: 边框样式（如 tk.RAISED, tk.SUNKEN 等）
anchor: 文本对齐方式（如 tk.CENTER, tk.W, tk.E）
justify: 多行文本对齐方式（tk.LEFT, tk.CENTER, tk.RIGHT）
wraplength: 自动换行的最大宽度
underline: 指定下划线位置（用于快捷键）
state: 控件状态（'normal', 'disabled', 'readonly'）
cursor: 鼠标悬停时的光标形状（如 'hand2', 'arrow'）
takefocus: 是否允许控件获取焦点（True/False 或 0/1）
compound: 图像和文字的组合方式（如 tk.TOP, tk.LEFT）
"""

def resource_path(relative_path):
    """兼容开发环境和PyInstaller打包环境"""
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)  # 打包后的临时路径
    print(os.path.abspath("."), relative_path)
    return os.path.join(os.path.abspath("."), relative_path)  # 开发时路径

database_path = resource_path("users.db")


# 数据库连接类：处理用户数据的存储和检索
class DatabaseConnect:
    def __init__(self, db_path=database_path):
        """
        初始化数据库连接
        :param db_path: 数据库文件路径，默认为上级目录的users.db
        """
        base_dir = os.path.dirname(os.path.abspath(__file__))  # 获取当前文件所在目录
        actual_db_path = db_path
        os.makedirs(os.path.dirname(actual_db_path), exist_ok=True)  # 确保数据库目录存在
        self.conn = sqlite3.connect(actual_db_path)  # 连接数据库

    def db_register(self, user_id, username, password, email):
        """
        注册新用户
        :param user_id: 用户ID
        :param username: 用户名
        :param password: 密码
        :param email: 邮箱
        :return: 注册成功返回True，失败返回False
        """
        try:
            self.conn.execute(
                "insert into users (user_id, username, password, email) values (?, ?, ?, ?)",
                (user_id, username, password, email)
            )  # 执行插入语句
            self.conn.commit()  # 提交事务
            return True
        except Exception as e:
            print(f"数据库错误: {e}")  # 打印错误
            return False
    def db_login(self, user_id, password):
        """
        验证用户登录
        :param user_id: 用户ID
        :param password: 密码
        :return: 登录成功返回用户信息元组，失败返回None
        """
        try:
            cursor = self.conn.execute("select * from users where user_id=? and password=?", (user_id, password))  # 查询用户
            return cursor.fetchone()  # 返回结果，用户号的唯一性，最多的一条记录，或者None
        except Exception as e:
            print(f"数据库登录错误: {e}")  # 打印错误
            return None

    def db_getinfo(self, user_id):
        """
        获取用户信息
        :param user_id: 用户ID
        :return: 用户信息元组，如果用户不存在返回None
        """
        try:
            cursor = self.conn.execute("SELECT * FROM users WHERE user_id=?", (user_id,))  # 查询用户信息
            return cursor.fetchone()  # 返回第一条结果
        except Exception as e:
            print(f"数据库获取用户信息错误: {e}")  # 打印错误
            return None

    def close(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()  # 关闭数据库

# 登录窗口类：处理用户登录界面和逻辑
class LoginWindow(tk.Frame):
    def __init__(self, master, db_con, login_success_callback):
        """
        初始化登录窗口
        :param master: 父窗口
        :param db_con: 数据库连接对象
        :param login_success_callback: 登录成功后的回调函数
        """
        super().__init__(master)  # 初始化父类
        self.db_con = db_con  # 保存数据库连接
        self.login_success_callback = login_success_callback  # 登录成功回调
        self.pack(pady=20)

        # 创建用户ID输入框
        tk.Label(self, text="用户ID ").pack()
        self.userid_entry = tk.Entry(self)
        self.userid_entry.pack(pady=5)

        # 创建密码输入框
        tk.Label(self, text="密码").pack()
        self.password_entry = tk.Entry(self, show="*")  # 密码显示为星号
        self.password_entry.pack(pady=5)

        # 创建登录和注册按钮
        tk.Button(self, text="登录", command=self.login).pack(pady=10)
        tk.Button(self, text="注册", command=self.open_register).pack()

        # 添加提示信息文本框，用于提示
        info_text = (
            "欢迎使用简易聊天客户端\n\n"
            "测试ID以及密码如下：\n"
            "账户：yh00001,yh00002,...,yh00011\n"
            "密码：pw00001,pw00002,...,pw00011")
        tk.Message(self, text=info_text, width=300, justify='center',relief='groove', bd=2,).pack(pady=(10, 5))

    def open_register(self):
        """打开注册窗口"""
        RegisterWindow(self.master, self.db_con)  # 打开注册窗口

    def login(self):
        """用户登录"""
        # 获取输入数据
        user_id = self.userid_entry.get().strip()
        password = self.password_entry.get()

        # 确保输入不为空
        if not all([user_id, password]):
            messagebox.showwarning("输入错误", "用户ID和密码不能为空")
            return

        # 验证用户登录信息
        user_id_pw = self.db_con.db_login(user_id, password)  # (user_id,password)  # 为空表示数据库没有匹配到该用户ID与密码
        user_info = self.db_con.db_getinfo(user_id) #(user_id,username,password,email) # 为空表示数据库没有匹配到该用户ID信息
        if user_id_pw is None and user_info is not None: # 为空证明数据库存在用户ID但没有匹配用户名和密码
            messagebox.showerror("错误", "密码错误")
            return
        if user_info is None:  # 为空证明数据库没有匹配到该用户ID信息
            messagebox.showerror("错误", "用户ID不存在")
            return

        # 登录成功，调用回调函数
        self.login_success_callback(user_id_pw[0],user_id_pw[1])


# 注册窗口类：处理用户注册界面
class RegisterWindow(tk.Toplevel):
    def __init__(self, master, db_con):
        """
        初始化注册窗口
        :param master: 父窗口
        :param db_con: 数据库连接对象
        """
        super().__init__(master)  # 初始化父类
        self.db_con = db_con  # 保存数据库连接
        self.title("用户注册")  # 设置窗口标题
        self.geometry("400x350")  # 设置窗口大小
        self.transient(master)  # 设置为master的瞬态窗口
        self.grab_set()  # 捕获焦点，使窗口模态

        # 创建用户ID输入框
        tk.Label(self, text="用户ID").pack(pady=(10, 0))  # 标签
        self.user_id_entry = tk.Entry(self)  # 输入框
        self.user_id_entry.pack(fill=tk.X, padx=20)

        # 创建用户名输入框
        tk.Label(self, text="用户名").pack(pady=(10, 0))
        self.username_entry = tk.Entry(self)
        self.username_entry.pack(fill=tk.X, padx=20)

        # 创建密码输入框
        tk.Label(self, text="密码").pack(pady=(10, 0))
        self.password_entry = tk.Entry(self, show="*")  # 密码显示为星号
        self.password_entry.pack(fill=tk.X, padx=20)

        # 创建邮箱输入框
        tk.Label(self, text="邮箱").pack(pady=(10, 0))
        self.email_entry = tk.Entry(self)
        self.email_entry.pack(fill=tk.X, padx=20)

        # 创建注册按钮
        tk.Button(self, text="注册", command=self.register).pack(pady=20)

    def register(self):
        """处理用户注册"""
        # 获取并清理输入数据
        user_id = self.user_id_entry.get().strip()
        username = self.username_entry.get().strip()
        password = self.password_entry.get()  # 密码内容可能存在空格不用去掉
        email = self.email_entry.get().strip()

        # 验证所有字段都已填写
        if not all([user_id, username, password, email]):
            messagebox.showwarning("提示", "请填写所有字段", parent=self)
            return

        # 检查用户ID是否已存在
        if self.db_con.db_getinfo(user_id):
            messagebox.showerror("注册失败", "用户ID已存在", parent=self)
            return

        # 尝试注册新用户
        if self.db_con.db_register(user_id, username, password, email):
            messagebox.showinfo("注册成功", "注册成功，请登录", parent=self)
            self.destroy()
        else:
            messagebox.showerror("注册失败", "用户ID或用户名可能已存在，或发生其他错误", parent=self)

# 聊天窗口类：处理聊天界面和消息收发
class ChatWindow(tk.Frame):
    def __init__(self, master, user_id, username, sock, logout_callback):
        """
        初始化聊天窗口
        :param master: 父窗口
        :param user_id: 用户ID
        :param username: 用户名
        :param sock: 网络套接字对象
        :param logout_callback: 登出回调函数
        """
        super().__init__(master)  # 初始化父类
        self.master = master    # 保存主窗口
        self.sock = sock        # 保存socket对象
        self.user_id = user_id  # 登录账号
        self.username = username          # 用户昵称，用于聊天显示和服务器端识别
        self.friend_list_for_pm = []      # 存储除自己外的其他用户名，用于私聊目标判断
        self.current_chat_target = "all"  # 聊天对象，"all" 群聊
        self.logout_callback = logout_callback  # 登出回调
        self.running = True     # 控制接收消息线程的运行状态
        self.images_refs = []   # 防止图片被垃圾回收

        # 确保下载目录存在
        os.makedirs(downloads_dir, exist_ok=True)

        # 构建聊天界面
        self.build_chat_ui()
        self.pack(fill=tk.BOTH, expand=True)

        # 启动消息接收线程
        self.receive_thread = threading.Thread(target=self.receive_messages, daemon=True)
        self.receive_thread.start()

    def build_chat_ui(self):
        """构建聊天界面"""
        # 创建顶部信息栏
        top_frame = tk.Frame(self)
        top_frame.pack(fill=tk.X, pady=5, padx=5)

        # 显示用户信息
        tk.Label(top_frame, text=f"欢迎：{self.username} ({self.user_id})", font=("黑体", 12), fg="blue").pack(side=tk.LEFT, padx=10)

        # 退出登录按钮
        btn_logout = tk.Button(top_frame, text="退出登录", command=self.logout)
        btn_logout.pack(side=tk.RIGHT, padx=10)

        # 聊天区域设置
        main_chat_frame = tk.Frame(self)
        main_chat_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # 左侧用户列表区域
        left_frame = tk.Frame(main_chat_frame, width=200)
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 5))
        # 禁止left_frame的自动布局传播，以确保其大小不变
        left_frame.pack_propagate(False)

        # 在线用户标签和列表
        self.label_online_users = tk.Label(left_frame, text="在线用户: (0)")
        self.label_online_users.pack(pady=5)
        self.listbox_friends = tk.Listbox(left_frame)
        self.listbox_friends.pack(fill=tk.BOTH, expand=True)
        self.listbox_friends.insert(tk.END, "所有人")  # "所有人" 始终在第一位
        self.listbox_friends.bind('<<ListboxSelect>>', self.on_select_friend) # 为朋友列表框选择事件绑定处理函数
        self.listbox_friends.selection_set(0)  # 默认选中 "所有人"

        # 右侧聊天区域
        right_frame = tk.Frame(main_chat_frame)
        right_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # 聊天文本区域的样式
        self.chat_text = ScrolledText(right_frame, state='disabled', width=70, height=25)
        self.chat_text.pack(fill=tk.BOTH, expand=True, pady=(0, 5))

        # 配置文本标签样式
        self.chat_text.tag_configure("time_tag", foreground='gray', font=('Arial', 8))   # 时间标签样式
        self.chat_text.tag_configure("self_message_align", justify='right', rmargin=10)                # 自己消息对齐方式
        self.chat_text.tag_configure("other_message_align", justify='left', lmargin1=5, lmargin2=5)    # 朋友消息对齐方式
        self.chat_text.tag_configure("self_name_color", foreground='darkgreen', font=('黑体', 10, 'bold')) #  自己消息名称颜色
        self.chat_text.tag_configure("other_name_color", foreground='darkblue', font=('黑体', 10, 'bold')) #  朋友消息名称颜色
        self.chat_text.tag_configure("self_text_color", foreground='black')  #  自己消息文本颜色
        self.chat_text.tag_configure("other_text_color", foreground='black') #  朋友消息文本颜色
        self.chat_text.tag_configure("system", foreground='purple', justify='center', font=('黑体', 9, 'italic')) # 系统消息样式
        self.chat_text.tag_configure("file_link", foreground="blue", underline=True)  # 文件链接样式
        self.chat_text.tag_configure("error_text", foreground="red")               # 错误消息样式

        # 底部消息输入区域
        entry_frame = tk.Frame(right_frame)
        entry_frame.pack(fill=tk.X, pady=5)
        self.entry_message = tk.Entry(entry_frame)
        self.entry_message.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        self.entry_message.bind("<Return>", lambda e: self.send_text_message()) # 绑定回车按键

        # 发送消息功能按钮
        btn_send = tk.Button(entry_frame, text="发送", command=self.send_text_message)
        btn_send.pack(side=tk.LEFT, padx=(0, 5)) #  按钮布局
        # 上传文件功能按钮
        btn_upload = tk.Button(entry_frame, text="上传文件", command=self.upload_file)
        btn_upload.pack(side=tk.LEFT, padx=(0, 5)) #  按钮布局
        # 下载文件功能按钮-这里是打开了downloads文件夹
        btn_open_downloads = tk.Button(entry_frame, text="下载文件夹", command=lambda: self.open_file_command(downloads_dir))
        btn_open_downloads.pack(side=tk.LEFT) # 按钮布局

    def on_select_friend(self, event):
        """
        处理用户选择聊天对象的事件
        :param event: 选择事件对象
        """
        selection = event.widget.curselection() # 获取用户在列表框中选择的项的索引
        if selection: # 如果选择
            idx = selection[0] # 获取用户在列表框中选择的项的索引
            selected_user_display_name = self.listbox_friends.get(idx)  # 获取用户在列表框中选择的项的显示名称
            if selected_user_display_name == "所有人": # 获取用户在列表框中选择的项的索引
                self.current_chat_target = "all"  #  设置当前聊天对象
            else:  # 如果是特定用户，设置当前聊天目标为选中的用户显示名称
                self.current_chat_target = selected_user_display_name #  设置当前聊天对象
            self.show_system_message(f"切换聊天对象到: {self.current_chat_target}") #  显示系统消息

    def send_text_message(self):
        """发送文本消息"""
        content = self.entry_message.get().strip()  # 获取输入内容
        if not content: # 如果输入内容为空，不发送消息
            return
        message = {
            "type": "chat", #  消息类型
            "from": self.username,  #  发送方名称
            "to": self.current_chat_target,  #  接收方名称
            "content": content, #  消息内容
            "time": datetime.now().strftime('%Y-%m-%d %H:%M:%S')  # 消息时间
        }
        if self.send_raw_message(message): # 发送消息成功
            self.entry_message.delete(0, tk.END)  # 清空输入框
            if self.current_chat_target == "all" or self.current_chat_target == message["to"]:  #  如果对象是"所有人"或者接收方，则显示消息
                self.display_message(self.username, content, message["time"], is_self=True)  # 显示消息

    def send_raw_message(self, message_dict):
        """
        发送原始消息到服务器
        :param message_dict: 消息字典对象
        :return: 发送成功返回True，失败返回False
        """
        try:
            data = json.dumps(message_dict).encode('utf-8')  # 序列化消息为JSON并编码
            header = f"{len(data):<{header_length}}".encode('utf-8')  # 构造消息头
            self.sock.sendall(header + data)  # 发送消息
            return True
        except Exception as e:  #  异常处理，显示错误信息
            self.show_system_message(f"发送失败: {e}")
            return False

    def receive_messages(self):
        """接收消息的线程函数"""
        while self.running: #  循环接收消息
            try:
                header = self.sock.recv(header_length) #  接收消息头部
                if not header: # 如果头部为空，断开连接
                    break
                message_length = int(header.decode('utf-8').strip()) # 解析消息长度

                # 接收完整消息内容
                full_message_data = b'' #  创建一个空的字节数组
                while len(full_message_data) < message_length:  #  循环接收消息内容
                    chunk = self.sock.recv(min(4096, message_length - len(full_message_data)))   #  接收数据块
                    if not chunk: #  如果接收数据块为空，断开连接
                        self.running = False  # 设置运行标志为false
                        break # 退出循环
                    full_message_data += chunk  # 将接收的数据块添加到完整消息内容中

                if not self.running:
                    break  # 如果运行标志被设置为false，退出

                if len(full_message_data) < message_length: # 如果接收的数据不完整，显示错误信息并继续下一次循环
                    self.show_system_message("接收消息不完整，可能服务器已关闭")
                    continue

                message = json.loads(full_message_data.decode('utf-8')) # 解析消息
                self.master.after(0, self.process_gui_update, message)  # 在主线程中更新GUI

            except Exception as e: #  异常处理，显示错误信息
                if self.running: self.show_system_message(f"接收错误: {e}")
                break

    #     if self.running:  # 如果循环在仍然"运行"时意外退出
    #         self.handle_server_disconnection() # 处理服务器断开连接的情况
    #
    # def handle_server_disconnection(self):
    #     """
    #     处理服务器断开连接的情况
    #     - 停止接收线程
    #     - 显示提示信息
    #     - 关闭套接字
    #     """
    #     if self.running:  # 防止多次调用
    #         self.running = False
    #         self.show_system_message("与服务器连接已断开，请重新登录。")
    #         if self.sock:
    #             try:
    #                 self.sock.close()
    #             except:
    #                 pass  # 忽略关闭时的错误
    #         self.sock = None

    def process_gui_update(self, msg):
        """
        在主线程中处理消息并更新GUI界面
        :param msg: 消息字典对象
        """
        mtype = msg.get("type") # 消息类型
        sender = msg.get("from")  # 发送方名称
        content = msg.get("content") # 消息内容
        time_str = msg.get("time", datetime.now().strftime('%Y-%m-%d %H:%M:%S')) # 消息时间
        to = msg.get("to")  # 接收方名称

        if mtype == "chat":
            is_self_sent = (sender == self.username) #  判断是否是自己发送的
            should_display = (to == "all") or (is_self_sent and to == self.current_chat_target) or \
                             (not is_self_sent and sender == self.current_chat_target and to == self.username)  # 判断是否应该显示消息
            if should_display and not is_self_sent: #  如果消息应该显示且不是自己发送的
                self.display_message(sender, content, time_str, is_self=False) # 显示消息
        elif mtype == "system": #  系统消息
            self.show_system_message(content) #  显示系统消息

        elif mtype == "file": # 文件消息
            filename = msg.get("filename") # 文件名
            b64_content = content  # 文件内容
            is_self_sent = (sender == self.username) # 判断是否是自己发送的
            should_display = (to == "all") or (is_self_sent and to == self.current_chat_target) or \
                             (not is_self_sent and sender == self.current_chat_target and to == self.username) # 判断是否应该显示消息
            if should_display and not is_self_sent: #  如果消息应该显示且不是自己发送的
                self.display_file_message(sender, filename, b64_content, time_str, is_self=False)  # 显示文件消息

        elif mtype == "user_list": #  用户列表消息
            server_users_nicknames = msg.get("users", []) # 用户列表
            self.update_online_users_listbox(server_users_nicknames) #  更新在线用户列表框和计数器

    def update_online_users_listbox(self, server_user_nicknames_list):
        """
        更新在线用户列表框和计数器
        :param server_user_nicknames_list: 服务器发送的在线用户昵称列表
        """
        current_selection = self.listbox_friends.get(self.listbox_friends.curselection()) if self.listbox_friends.curselection() else "所有人" # 获取当前选中的条目
        self.listbox_friends.delete(1, tk.END)  # 清空列表框
        display_nicknames = sorted([nick for nick in server_user_nicknames_list if nick != self.username])  #  排序并过滤掉自己的昵称
        for nick in display_nicknames:   # 遍历昵称列表
            self.listbox_friends.insert(tk.END, nick)  #  添加昵称
        self.label_online_users.config(text=f"在线用户 ({len(server_user_nicknames_list)})") #  更新在线用户计数器
        try:
            idx = self.listbox_friends.get(0, tk.END).index(current_selection) # 获取当前选中的条目的索引
            self.listbox_friends.selection_set(idx) # 设置当前选中的条目
            self.listbox_friends.see(idx) #  滚动到当前选中的条目
        except Exception as e:  # 如果当前选中的条目不存在，则选择第一个条目
            self.listbox_friends.selection_set(0)
            self.current_chat_target = "all"

    def display_message(self, sender_nick, content, time_str, is_self):
        """
        在聊天区域显示消息
        :param sender_nick: 发送者昵称
        :param content: 消息内容
        :param time_str: 时间字符串
        :param is_self: 是否是自己发送的消息
        """
        self.chat_text.configure(state='normal')
        if is_self: #  如果是自己发送的消息
            self.chat_text.insert(tk.END, f"[{time_str}] ", ("time_tag", "self_message_align")) # 插入时间标签和发送者名称
            self.chat_text.insert(tk.END, f"我 ({sender_nick})\n", ("self_name_color", "self_message_align")) # 插入发送者名称
            self.chat_text.insert(tk.END, f"{content}\n\n", ("self_text_color", "self_message_align")) # 插入消息内容
        else: #  否则是接收的消息
            self.chat_text.insert(tk.END, f"[{time_str}] ", ("time_tag", "other_message_align")) #  插入时间标签和发送者名称
            self.chat_text.insert(tk.END, f"{sender_nick}\n", ("other_name_color", "other_message_align")) #  插入发送者名称
            self.chat_text.insert(tk.END, f"  {content}\n\n", ("other_text_color", "other_message_align")) #  插入消息内容
        self.chat_text.see(tk.END) # 滚动到最新消息
        self.chat_text.configure(state='disabled') #  禁止编辑

    def show_system_message(self, content):
        """
        显示系统消息
        :param content: 系统消息内容
        """
        self.chat_text.configure(state='normal') # 允许编辑
        self.chat_text.insert(tk.END, f"[{datetime.now().strftime('%H:%M:%S')}] {content}\n\n", "system") #  插入系统消息
        self.chat_text.see(tk.END)  # 滚动显示最新消息
        self.chat_text.configure(state='disabled') # 禁止编辑

    def display_file_message(self, sender_nick, filename, b64content, time_str, is_self):
        """
        显示文件消息
        :param sender_nick: 发送者昵称
        :param filename: 文件名
        :param b64content: base64编码的文件内容
        :param time_str: 时间字符串
        :param is_self: 是否是自己发送的文件 (上传)
        """
        self.chat_text.configure(state='normal') #  允许编辑

        # 避免文件名冲突，根据时间和发送接受用户创建有唯一的文件名进行本地保存
        unique_filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{sender_nick}_{filename}"
        file_path = os.path.join(downloads_dir, unique_filename) # 创建文件路径

        # 从Base64解码并保存文件
        try:
            file_data = base64.b64decode(b64content) #  解码Base64
            with open(file_path, "wb") as f: #  打开文件并写入数据
                f.write(file_data) #  写入数据
        except Exception as e: #  如果保存失败，则显示错误消息
            self.show_system_message(f"保存文件 '{filename}' 失败: {e}") # 显示错误消息
            self.chat_text.configure(state='disabled') # 禁止编辑
            return

        align_tag = "self_message_align" if is_self else "other_message_align"  #  选择对齐标签，是自己还是接收
        name_tag = "self_name_color" if is_self else "other_name_color"         #  选择名称标签，是自己还是接收
        text_tag = "self_text_color" if is_self else "other_text_color"         #  选择文本标签


        self.chat_text.insert(tk.END, f"[{time_str}] ", ("time_tag", align_tag))  # 插入时间戳和发送者信息
        if is_self:
            self.chat_text.insert(tk.END, f"您上传了文件:\n", (name_tag, align_tag)) #  插入发送信息
        else:
            self.chat_text.insert(tk.END, f"{sender_nick} 发送了文件 (已自动下载):\n", (name_tag, align_tag)) #  插入接收信息

        # 检查是否为图片以进行预览
        ext = filename.split('.')[-1].lower() if '.' in filename else ''
        is_image = ext in ['png', 'jpg', 'jpeg', 'gif', 'bmp']

        if is_image:
            try:
                pil_image = Image.open(file_path)  #  加载图片
                pil_image.thumbnail((150, 150)) #  缩放图片
                photo = ImageTk.PhotoImage(pil_image) #  创建图片对象
                self.images_refs.append(photo)  #  添加到引用列表
                self.chat_text.window_create(tk.END, window=tk.Label(self.chat_text, image=photo, padx=5, pady=5),padx=5, pady=5) # 插入图片标签和缩略图
                self.chat_text.insert(tk.END, f"\n文件名: {filename}\n\n", (text_tag, align_tag)) #  插入文件名
            except Exception as e: #  如果图片加载失败，则插入错误信息
                self.chat_text.insert(tk.END, f"  [图片加载失败] 文件名: {filename}\n\n",(text_tag, "error_text", align_tag))
        else:
            clickable_text = f"✅已下载: {filename} (点击打开)\n\n" #  创建可点击的文本
            tag_name = f"file_link_{file_path}"   #  创建标签名
            start_index = self.chat_text.index(tk.END)  #  获取插入位置
            self.chat_text.insert(tk.END, clickable_text, (text_tag, "file_link", align_tag, tag_name)) #  插入可点击文本
            end_index = self.chat_text.index(tk.INSERT)   #  获取插入位置
            self.chat_text.tag_bind(tag_name, "<Button-1>", lambda e, p=file_path: self.open_file_command(p))   #  绑定点击事件
            self.chat_text.tag_bind(tag_name, "<Button-3>", lambda e, p=file_path: self.copy_path_command(e, p)) #  绑定右键事件

        self.chat_text.see(tk.END) # 滚动到最新消息
        self.chat_text.configure(state='disabled') # 禁止编辑

    def open_file_command(self,pa):
        """打开下载文件夹"""
        path = os.path.realpath(pa) # 获取下载目录的绝对路径
        try:
            if sys.platform == "win32":   # Windows系统使用os.startfile方法打开文件夹
                os.startfile(path)
            if sys.platform == "darwin":  # macOS系统使用subprocess调用"open"命令打开文件夹
                subprocess.call(["open", path])
        except Exception as e:   # 异常处理，弹窗显示错误信息
            self.show_system_message(f"打开下载文件夹失败: {e}")
            messagebox.showerror("错误", f"无法打开文件夹 '{path}': {e}", parent=self)

    def copy_path_command(self, event, path):
        self.master.clipboard_clear() #  清空剪贴板
        self.master.clipboard_append(os.path.realpath(path))  #  添加文件路径
        messagebox.showinfo("路径已复制", f"文件路径已复制到剪贴板:\n{os.path.realpath(path)}", parent=self) #  显示提示信息
        return "break" # 返回"break"，阻止默认事件

    def upload_file(self):
        """处理文件上传"""
        filepath = filedialog.askopenfilename(title="选择要上传的文件", parent=self)  # 打开文件选择对话框
        if not filepath: # 如果用户取消选择文件，则返回
            return

        filename = os.path.basename(filepath)  # 获取文件名
        try:
            with open(filepath, "rb") as f:   #  打开文件并读取数据
                file_data = f.read()

            if len(file_data) > 30 * 1024 * 1024:  # 10MB limit
                messagebox.showwarning("上传失败", "文件过大，请选择小于30MB的文件。", parent=self) # 显示警告消息
                return

            b64_content = base64.b64encode(file_data).decode('utf-8')  # 编码为base64
            message = {
                "type": "file", #  消息类型为文件
                "from": self.username, # 发送
                "to": self.current_chat_target, # 接收
                "filename": filename,# 文件名
                "content": b64_content, # 文件内容
                "time": datetime.now().strftime('%Y-%m-%d %H:%M:%S') # 时间
            }
            if self.send_raw_message(message):   #  发送消息
                self.show_system_message(f"文件 '{filename}' 已成功上传至服务器。") # 显示成功消息
                if self.current_chat_target == "all" or self.current_chat_target == message["to"]:  # 如果当前聊天对象是"all"或接收者，则显示消息
                    self.display_file_message(self.username, filename, b64_content, message["time"], is_self=True) #  显示消息

        except Exception as e:
            messagebox.showerror("上传失败", f"文件上传时发生错误：{e}", parent=self)

    def logout(self):
        """处理用户登出"""
        if not messagebox.askokcancel("退出", "确定要退出登录吗？", parent=self):
            return
        self.running = False
        if self.sock:
            try:
                self.sock.shutdown(socket.SHUT_RDWR)
                self.sock.close()
            except (OSError, socket.error):
                pass
        self.sock = None
        self.logout_callback()


# 聊天客户端类，统一管理其他类
class ChatClient:
    def __init__(self):
        """初始化聊天客户端"""
        self.db_con = DatabaseConnect()  # 创建数据库连接
        self.sock = None  # socket对象
        self.user_id = None  # 登录账号
        self.username = None  # 用户昵称

        # 创建主窗口
        self.root = tk.Tk()
        self.root.title("聊天程序客户端")
        self.root.geometry("800x600")  # 设置初始窗口大小

        self.login_frame = None
        self.chat_frame = None
        self.show_login_window()

        if not os.path.exists(downloads_dir): # 确保下载目录存在，如果不存在则创建
            os.makedirs(downloads_dir)

        # 设置窗口关闭事件处理
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.mainloop()

    def show_login_window(self):
        """显示登录窗口"""
        if self.chat_frame: # 如果存在聊天窗口，销毁
            self.chat_frame.destroy()
            self.chat_frame = None
        if self.login_frame: # 如果存在登录窗口，销毁
            self.login_frame.destroy()

        self.user_id = None # 初始化用户ID
        self.username = None # 初始化用户名
        if self.sock:  #  如果存在关闭套接字连接
            try: self.sock.close()
            except: pass
            self.sock = None

        self.login_frame = LoginWindow(self.root, self.db_con, self.on_login_success) # 创建并显示新的登录窗口实例
        self.login_frame.pack(pady=20)
        self.root.title("登录 - 简易聊天客户端")
    def on_login_success(self, user_id, username):
        """
        处理登录成功事件
        :param user_id: 用户ID
        :param username: 用户名
        """
        self.user_id = user_id
        self.username = username
        # 尝试连接服务器
        if not self.connect_server():
            messagebox.showerror("连接失败", "无法连接到聊天服务器。请检查服务器是否运行。")
            return

        try:
            self.sock.sendall(self.username.encode('utf-8'))  # 发送用户名到Socket
            self.sock.settimeout(5.0)           # 设置Socket读取超时时间为5秒，防止读取超时
            response = self.sock.recv(1024).decode('utf-8')# 接收Socket响应，解码为字符串
            self.sock.settimeout(None) # 移除Socket读取超时设置，恢复默认行为

            # 根据服务器响应处理登录结果
            if response != "USERNAME_OK":
                messagebox.showerror("登录失败", response)
                self.sock.close()
                self.sock = None
                return

        except Exception as e:
            messagebox.showerror("登录失败", f"与服务器通信时发生错误: {e}") # 异常处理
            if self.sock:
                self.sock.close()
            self.sock = None
            return

        # 登录成功后，隐藏登录界面并显示聊天界面
        if self.login_frame:
            self.login_frame.pack_forget()
        self.root.title(f"聊天中 - {self.username} ({self.user_id})")
        self.chat_frame = ChatWindow(self.root, self.user_id, self.username, self.sock, self.logout_from_chat)

    def logout_from_chat(self):
        """处理从聊天窗口登出"""
        self.show_login_window()  # 回到登录窗口

    def connect_server(self):
        """
        连接聊天服务器
        :return: 连接成功返回True，失败返回False
        """
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)  # 创建socket对象，使用TCP协议
            self.sock.settimeout(5.0)        # 设置Socket读取超时时间为5秒,  防止读取超时
            self.sock.connect(('127.0.0.1', 12345)) # 连接服务器，指定服务器IP和端口
            self.sock.settimeout(None)      # 连接成功后，取消非阻塞模式
            return True
        except Exception as e:
            print(f"连接服务器时发生错误: {e}") # 捕获异常，打印错误信息
            return False

    def on_close(self):
        """处理窗口关闭"""
        if messagebox.askokcancel("退出", "确定要退出聊天客户端吗？"):  # 确认是否退出
            if self.chat_frame:  # 停止聊天功能
                self.chat_frame.running = False
            if self.sock:     # 关闭网络连接
                self.sock.shutdown(socket.SHUT_RDWR)
                self.sock.close()
            if self.db_con:  # 关闭数据库连接
                self.db_con.close()
            self.root.destroy() # 销毁应用程序窗口


if __name__ == "__main__":
    app = ChatClient()  # 启动聊天客户端