import socket  # 导入socket模块，用于网络通信
import threading  # 导入threading模块，用于多线程处理
import tkinter as tk  # 导入tkinter模块并简写为tk，用于GUI界面
from tkinter import ttk, messagebox, simpledialog  # 从tkinter导入ttk、messagebox和simpledialog，用于增强界面和弹窗
from tkinter.scrolledtext import ScrolledText  # 导入ScrolledText控件，用于带滚动条的文本框
from datetime import datetime  # 导入datetime模块，用于处理日期和时间
import json  # 导入json模块，用于处理JSON数据
import os  # 导入os模块，用于文件和路径操作
import base64  # 导入base64模块，用于文件内容的编码和解码
import warnings    # 导入warnings模块以处理警告信息
warnings.filterwarnings("ignore", message="iCCP: known incorrect sRGB profile") # 忽略关于iCCP的警告信息

host = '127.0.0.1'  # 监听本机网卡
port = 12345  # 服务器监听的端口号
header_length = 10  # 消息头长度，用于标识消息体长度
file_storage_dir = "serverfiles"  # 文件存储目录


class ServerGUI:  # 聊天服务器主界面类
    """
    聊天服务器界面设计类
    - 管理服务器Socket、客户端连接、文件收发、系统消息广播等
    - 提供图形化界面用于监控和管理服务器
    """
    def __init__(self, master):  # 初始化服务器界面和Socket
        """
        初始化服务器界面和Socket
        :param master: Tk主窗口
        """
        self.master = master  # 保存主窗口对象
        self.master.title("聊天服务器 - 控制面板")  # 设置窗口标题
        self.master.geometry("750x550")  # 设置窗口大小
        os.makedirs(file_storage_dir, exist_ok=True)  # 创建文件存储目录（如果不存在）

        self.clients = {}  # {昵称: socket对象}，记录在线的客户
        self.file_records = []  # 文件记录列表
        self.lock = threading.Lock()  # 线程锁，保证多线程安全

        # UI界面布局设计
        main_frame = tk.Frame(master)  # 创建主框架
        main_frame.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)  # 填充主框架

        # 顶部显示在线人数、广播按钮
        top_frame = tk.Frame(main_frame)   # 创建顶部栏
        top_frame.pack(fill=tk.X, pady=5)  # 填充顶部栏
        self.label_online = tk.Label(top_frame, text="在线人数：0", font=("Arial", 10))  # 在线人数标签
        self.label_online.pack(side=tk.LEFT, padx=10)    # 放置在线人数标签
        self.btn_broadcast = tk.Button(top_frame, text="广播系统消息", command=self.broadcast_message_prompt)  # 广播按钮
        self.btn_broadcast.pack(side=tk.RIGHT, padx=10)  # 放置广播按钮

        # 选项卡：日志、文件专区
        self.notebook = ttk.Notebook(main_frame) # 创建控件
        self.notebook.pack(pady=5, fill="both", expand=True)  # 填充选项卡

        # 日志
        log_frame = ttk.Frame(self.notebook)  # 创建日志页面
        self.notebook.add(log_frame, text='服务器日志')  # 添加日志页面到选项卡
        self.log_area = ScrolledText(log_frame, state='disabled', font=("Consolas", 10), wrap=tk.WORD)  # 日志文本区
        self.log_area.pack(padx=5, pady=5, fill=tk.BOTH, expand=True)  # 填充日志文本区

        # 文件专区
        file_frame = ttk.Frame(self.notebook)  # 创建文件专区页面
        self.notebook.add(file_frame, text='文件专区')  # 添加文件专区到选项卡
        file_controls_frame = tk.Frame(file_frame)  # 文件操作按钮区
        file_controls_frame.pack(fill=tk.X, padx=5, pady=5)  # 填充按钮
        tk.Button(file_controls_frame, text="打开存储文件夹", command=self.open_file_folder).pack(side=tk.LEFT)  # 打开文件夹按钮、链接对应函数
        tk.Button(file_controls_frame, text="删除所选文件", command=self.delete_selected_file).pack(side=tk.LEFT,padx=10)  # 删除文件按钮、链接对应函数

        # 文件表格
        cols = ("上传时间", "上传者", "接收者", "文件名", "存储路径")  # 文件表格的列名
        self.file_tree = ttk.Treeview(file_frame, columns=cols, show='headings')  # 创建文件表格
        for col in cols:  # 遍历每一列
            self.file_tree.heading(col, text=col)  # 设置表头
            if col == "存储路径":  # 如果是存储路径列
                self.file_tree.column(col, width=200, anchor=tk.W)  # 设置宽度和对齐方式
            elif col == "文件名":  # 如果是文件名列
                self.file_tree.column(col, width=150, anchor=tk.W)  # 设置宽度和对齐方式
            else:
                self.file_tree.column(col, width=100, anchor=tk.CENTER)  # 其他列设置宽度和居中
        self.file_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)  # 填充文件表格
        scrollbar = ttk.Scrollbar(file_frame, orient="vertical", command=self.file_tree.yview)  # 创建垂直滚动条
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)  # 放置滚动条
        self.file_tree.configure(yscrollcommand=scrollbar.set)  # 绑定滚动条

        # 启动服务器Socket
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)          # 创建TCP socket
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)  # 设置端口复用
        try:
            self.server_socket.bind((host, port))  # 绑定主机和端口
            self.server_socket.listen(5)  # 开始监听，最大连接数5
            threading.Thread(target=self.accept_clients, daemon=True).start()  # 启动线程接受客户端
            self.log(f"服务器已在 {host}:{port} 启动，正在监听中...")  # 日志记录服务器启动
        except Exception as e:
            self.log(f"!!! 服务器启动失败: {e}. 端口可能已被占用!!!")  # 启动失败日志
            messagebox.showerror("错误", f"无法启动服务器于 {host}:{port}。\n{e}\n请检查端口是否被占用或网络配置。")  # 弹窗报错
            master.destroy()  # 关闭主窗口

        master.protocol("WM_DELETE_WINDOW", self.on_close_server)  # 绑定窗口关闭事件


    def log(self, msg):  # 日志输出方法
        """
        线程安全地在日志区插入一条消息
        :param msg: 日志内容
        """
        self.master.after(0, self.insert_log, msg)  # 使用after方法线程安全插入日志

    def insert_log(self, msg):
        """
        在日志区插入一条消息
        :param msg: 日志内容
        """
        self.log_area.configure(state='normal')  # 设置文本区为可编辑
        self.log_area.insert(tk.END, f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")  # 插入日志
        self.log_area.see(tk.END)  # 滚动到末尾
        self.log_area.configure(state='disabled')  # 设置为只读

    def accept_clients(self):
        """
        循环接受客户端连接，每个连接新建线程处理
        """
        while True:  # 无限循环
            try:
                conn, addr = self.server_socket.accept()  # 接受客户端连接
                threading.Thread(target=self.handle_client, args=(conn, addr), daemon=True).start()  # 新线程处理
            except Exception as e:
                self.log(f"接受客户端连接时发生错误: {e}")  # 日志记录错误
                break  # 跳出循环

    def handle_client(self, conn, addr):
        """
        处理单个客户端的连接和消息收发
        :param conn: 客户端连接
        :param addr: 客户端地址
        """
        username_nickname = None  # 初始化用户名
        try:
            # 1. 首次接收昵称
            conn.settimeout(10.0)  # 设置超时时间
            username_nickname_bytes = conn.recv(1024)  # 接收昵称
            conn.settimeout(None)  # 取消超时
            if not username_nickname_bytes:  # 如果没有收到昵称
                self.log(f"来自 {addr} 的连接未能提供用户名，已关闭。")  # 日志
                conn.close()  # 关闭连接
                return  # 结束函数
            username_nickname = username_nickname_bytes.decode('utf-8').strip()  # 解码昵称
            # 2. 检查昵称唯一性
            with self.lock:  # 加锁
                if username_nickname in self.clients:  # 昵称已存在
                    conn.sendall(f"昵称 '{username_nickname}' 已被占用，请更换后重试。".encode('utf-8'))  # 发送占用信息
                    conn.close()  # 关闭连接
                    self.log(f"登录失败: 昵称 {username_nickname} ({addr}) 已被占用。")  # 日志
                    return  # 结束函数
                self.clients[username_nickname] = conn  # 添加到在线用户
                conn.sendall("USERNAME_OK".encode('utf-8'))  # 发送成功信息
            self.log(f"用户 '{username_nickname}' 从 {addr} 连接成功")  # 日志
            self.update_online_count()  # 更新在线人数
            self.broadcast_system_message(f"欢迎 '{username_nickname}' 加入聊天！", exclude_self_named=username_nickname)  # 广播欢迎
            self.broadcast_user_list()  # 广播用户列表
            # 3. 循环接收消息
            while True:  # 无限循环
                header = conn.recv(header_length)  # 接收消息头
                if not len(header):  # 如果头部为空
                    break  # 跳出循环
                message_length_str = header.decode('utf-8').strip()  # 解码消息长度
                if not message_length_str:  # 如果长度无效
                    self.log(f"用户 '{username_nickname}' 发送了无效的头部长度。")  # 日志
                    continue  # 跳过
                message_length = int(message_length_str)  # 转为整数
                full_message_data = b''  # 初始化消息体
                while len(full_message_data) < message_length:  # 未接收完
                    chunk = conn.recv(min(4096, message_length - len(full_message_data)))  # 分段接收
                    if not chunk:  # 如果断开
                        self.log(f"用户 '{username_nickname}' 在接收消息中途断开连接。")  # 日志
                        raise ConnectionResetError("Client disconnected mid-message")  # 抛出异常
                    full_message_data += chunk  # 拼接数据
                if len(full_message_data) < message_length:  # 如果消息不完整
                    self.log(f"用户 '{username_nickname}' 消息接收不完整。")  # 日志
                    continue  # 跳过
                message = json.loads(full_message_data.decode('utf-8'))  # 解码JSON消息
                self.process_message(username_nickname, message)  # 处理消息
        except Exception as e:
            self.log(f"处理用户 '{username_nickname or addr}' 时发生错误: {e}")  # 日志记录异常
        finally:
            # 客户端断开或异常，清理资源
            with self.lock:  # 加锁
                if username_nickname and username_nickname in self.clients:  # 如果用户在线
                    del self.clients[username_nickname]  # 移除用户
                    self.update_online_count()  # 更新人数
                    self.broadcast_system_message(f"用户 '{username_nickname}' 已下线。")  # 广播下线
                    self.broadcast_user_list()  # 广播用户列表
            if conn:
                conn.close()  # 关闭连接
            self.log(f"用户 '{username_nickname or addr}' 的连接已关闭。")  # 日志

    def send_message(self, conn, message_dict):
        """
        发送消息到指定客户端
        :param conn: 客户端socket
        :param message_dict: 消息字典
        :return: 发送成功True，失败False
        """
        try:
            data = json.dumps(message_dict).encode('utf-8')  # 序列化消息为JSON并编码
            header = f"{len(data):<{header_length}}".encode('utf-8')  # 构造消息头
            conn.sendall(header + data)  # 发送头和数据
            return True  # 返回成功
        except Exception as e:
            peername = conn.getpeername() if conn.fileno() != -1 else "N/A"  # 获取对端信息
            self.log(f"向 {peername} 发送消息时发生错误: {e}")  # 日志
            return False  # 返回失败

    def process_message(self, sender_nickname, message):
        """
        处理客户端发来的消息，根据类型分发
        :param sender_nickname: 发送者昵称
        :param message: 消息字典
        """
        msg_type = message.get("type")  # 获取消息类型
        to_nickname = message.get("to")  # 获取接收者昵称
        content = message.get("content")  # 获取消息内容
        # 根据消息类型处理消息
        if msg_type == "file":  # 如果是文件消息
            filename = message.get("filename")  # 获取文件名
            self.log(f"客户端 '{sender_nickname}' 上传了文件 '{filename}'")  # 记录日志
            self.handle_file_message(sender_nickname, message)  # 调用处理文件消息的方法
        elif msg_type == "chat":  # 如果是聊天消息
            self.log(f"'{sender_nickname}' 发送消息: '{content}'")  # 记录服务器日志
            if to_nickname == "all":  # 判断是群聊
                self.broadcast_chat_message(message, exclude_self_named=sender_nickname)  # 调用广播消息方法，排除发送者自身
            else:
                with self.lock:  # 加锁确保线程安全
                    recipient_conn = self.clients.get(to_nickname)  # 获取私聊目标的连接
                if recipient_conn:  # 如果目标在线
                    if not self.send_message(recipient_conn, message):  # 如果发送失败
                        self.log(f"发送私聊消息给 '{to_nickname}' 失败。")  # 记录日志
                else:  # 如果目标不在线
                    self.log(f"私聊目标 '{to_nickname}' 不在线。")  # 记录日志
        else:  # 如果是未知消息类型
            self.log(f"收到来自 '{sender_nickname}' 的未知类型的消息: '{msg_type}'")  # 记录日志

    def handle_file_message(self, sender_nickname, message):
        """
        处理文件消息，保存文件并转发给目标客户端
        :param sender_nickname: 发送者昵称
        :param message: 消息字典 (filename, content, to。。。)
        """
        filename = message.get("filename")  # 获取文件名
        b64_content = message.get("content")  # 获取base64内容
        to_nickname = message.get("to")  # 获取接收者
        try:
            file_data = base64.b64decode(b64_content)  # 解码base64内容
        except Exception as e:
            self.log(f"解码 '{sender_nickname}' 的文件 '{filename}' 失败: {e}")  # 日志
            return  # 结束
        # 为防止文件夹中文件名冲突，创建唯一的文件名
        safe_filename_base = "".join(c for c in filename if c.isalnum()  or c in ['.', '_', '-']).strip()  # 过滤文件名，排除一些特殊字符
        if not safe_filename_base:
            safe_filename_base = "untitled_file"  # 默认文件名
        unique_filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{sender_nickname}_{safe_filename_base}"  # 用当前时间+发送用户+原文件名来命名，保证文件名能唯一且清晰易懂
        file_path = os.path.join(file_storage_dir, unique_filename)  # 拼接完整路径
        # 创建文件存储目录并保存
        try:
            with open(file_path, "wb") as f:
                f.write(file_data)  # 写入文件
            self.log(f"成功保存了 '{sender_nickname}' 上传的文件。路径: '{file_path}'")  # 日志
        except Exception as e:
            self.log(f"保存来自 '{sender_nickname}' 的文件 '{unique_filename}' 失败: {e}")  # 日志
            return  # 结束

        # 记录文件上传信息
        record = {
            "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),  # 上传时间
            "sender": sender_nickname,  # 上传用户
            "receiver": to_nickname,    # 接收用户
            "filename": filename,       # 文件名
            "path": file_path           # 存储路径
        }
        with self.lock:
            self.file_records.append(record)                 # 添加到文件记录
        self.master.after(0, self.update_file_tree, record)  # 更新文件表格

        # 转发文件给接收者
        if to_nickname == "all":  # 群发
            self.log(f"向所有在线用户广播文件 '{filename}' (来自 '{sender_nickname}')。")  # 服务器日志
            self.broadcast_chat_message(message, exclude_self_named=sender_nickname)  # 广播文件，除发送用户
        else:
            with self.lock:
                recipient_conn = self.clients.get(to_nickname)  # 获取接收者连接
            if recipient_conn:
                self.log(f"将文件 '{filename}' 从 '{sender_nickname}' 转发给 '{to_nickname}'。")  # 日志
                if not self.send_message(recipient_conn, message):  # 发送文件
                    self.log(f"转发文件给 '{to_nickname}' 失败。")     # 日志

    def update_online_count(self):
        """
        更新在线人数显示
        """
        count = len(self.clients)  # 统计在线人数
        self.label_online.config(text=f"在线人数：{count}")  # 更新标签

    def broadcast_chat_message(self, message_dict, exclude_self_named=None):
        """
        广播聊天或文件消息
        :param message_dict: 消息字典
        :param exclude_self_named: 用来排除某个用户
        """
        with self.lock:
            current_clients = list(self.clients.items())  # 获取所有在线用户
        for nick, conn in current_clients:  # 遍历用户
            if nick == exclude_self_named:  # 排除用户
                continue
            if not self.send_message(conn, message_dict):  # 发送消息，失败会有提示
                self.log(f"向 '{nick}' 广播消息失败。")  # 日志

    def broadcast_system_message(self, msg_content, exclude_self_named=None):
        """
        广播系统消息到所有客户端
        :param msg_content: 消息内容
        :param exclude_self_named: 可选，排除某个昵称
        """
        message = {
            "type": "system",
            "time": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            "content": msg_content
        }
        self.broadcast_chat_message(message, exclude_self_named)  # 广播系统消息

    def broadcast_user_list(self):
        """
        向在线用户列表广播
        """
        with self.lock:
            nicknames = list(self.clients.keys())  # 获取所有昵称
        msg = {"type": "user_list", "users": nicknames}  # 构造消息
        self.broadcast_chat_message(msg)  # 广播

    def broadcast_message_prompt(self):
        """
        弹窗输入系统消息并广播
        """
        msg_content = simpledialog.askstring("广播消息", "请输入要广播给所有用户的系统消息：", parent=self.master)  # 弹窗输入
        if msg_content and msg_content.strip():  # 非空
            self.broadcast_system_message(msg_content.strip())  # 广播
        elif msg_content is not None:
            messagebox.showwarning("输入无效", "广播消息不能为空。", parent=self.master)  # 警告提示没有内容

    def update_file_tree(self, record):  # 更新文件表格
        """
        在文件表格中插入一条新记录
        :param record: 记录信息
        """
        self.file_tree.insert("", "end", iid=record['path'], values=(
            record['timestamp'],record['sender'],record['receiver'],record['filename'],record['path']))  # 插入表格

    def open_file_folder(self):  # 打开服务器文件存储文件夹
        """
        打开服务器文件存储文件夹
        """
        path = os.path.realpath(file_storage_dir)  # 获取文件夹的绝对路径
        try:
            os.startfile(path)  # 打开文件夹
        except Exception as e:
            self.log(f"打开文件夹 '{path}' 失败: {e}")  # 服务器日志
            messagebox.showerror("错误", f"无法打开文件夹 '{path}': {e}", parent=self.master)  # 弹窗报错

    def delete_selected_file(self):  # 删除选中的文件
        """
        删除选中的文件，并从表格和记录中移除
        """
        selected_items = self.file_tree.selection()  # 获取选中的文件
        if not selected_items: # 没有选中进行弹窗提醒
            messagebox.showwarning("警告", "请在文件列表中选择一个或多个要删除的文件。", parent=self.master)  # 警告
            return
        filenames_to_confirm = []  # 待确认的文件名列表
        for item_iid in selected_items:
            try:
                item_values = self.file_tree.item(item_iid, 'values')  # 获取文件信息
                filenames_to_confirm.append(item_values[3])  # 添加文件名
            except IndexError:
                filenames_to_confirm.append(os.path.basename(item_iid))  # 添加文件名
        confirm_msg = f"您确定要永久删除以下 {len(selected_items)} 个文件吗？\n\n" + "\n".join(filenames_to_confirm)  # 确认信息
        if messagebox.askyesno("确认删除", confirm_msg, parent=self.master):  # 确认删除
            deleted_count = 0  # 删除计数
            failed_count = 0   # 失败计数
            for file_path in selected_items:
                try:
                    os.remove(file_path)  # 删除文件
                    self.file_tree.delete(file_path)  # 从表格移除
                    with self.lock:
                        self.file_records = [rec for rec in self.file_records if rec['path'] != file_path]  # 移除记录
                    self.log(f"已删除文件: {file_path}")  # 日志
                    deleted_count += 1
                except Exception as e:
                    messagebox.showerror("删除失败", f"无法删除文件: {os.path.basename(file_path)}\n{e}",parent=self.master)  # 弹窗报错
                    self.log(f"删除文件 {file_path} 时出错: {e}")  # 日志
                    failed_count += 1
            if deleted_count > 0:
                messagebox.showinfo("删除成功", f"{deleted_count} 个文件已成功删除。", parent=self.master)  # 成功提示
            if failed_count > 0:
                messagebox.showwarning("部分删除失败", f"{failed_count} 个文件删除失败。", parent=self.master)  # 失败提示
    def on_close_server(self):  # 关闭服务器
        """
        关闭服务器，断开所有客户端连接，释放资源
        """
        # 确认用户是否真的想要关闭服务器
        if messagebox.askokcancel("关闭服务器", "确定要关闭服务器吗？所有在线用户将断开连接。", parent=self.master):
            self.log("服务器正在关闭...")  # 日志记录服务器关闭
            # 获取当前所有客户端连接的副本，以避免在关闭过程中修改原列表
            with self.lock:
                current_clients = list(self.clients.values())
            for conn in current_clients:   # 遍历所有客户端连接，逐个发送关闭通知并关闭连接
                try:   # 生成并发送关闭服务器的通知消息
                    shutdown_msg = {"type": "system", "content": "服务器已关闭，您已断开连接。",
                                    "time": datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
                    self.send_message(conn, shutdown_msg)  # 关闭客户端连接的读写功能，准备断开连接
                    conn.shutdown(socket.SHUT_RDWR)
                    conn.close() # 完全关闭客户端连接
                except Exception as e:  # 记录错误信息
                    self.log(f"关闭客户端连接时出错: {e}")
            self.clients.clear()  # 清空客户端连接列表
            if self.server_socket: # 如果服务器主socket存在，尝试关闭它
                try:
                    self.server_socket.close()
                except Exception as e: # 记录错误信息
                    self.log(f"关闭服务器主socket时出错: {e}")
            self.master.destroy()  # 销毁主窗口，完全退出应用程序


if __name__ == "__main__":  # 程序入口
    # 启动服务器GUI界面
    root = tk.Tk()  # 创建Tk主窗口
    app = ServerGUI(root)  # 创建服务器GUI对象
    root.mainloop()  # 进入主循环