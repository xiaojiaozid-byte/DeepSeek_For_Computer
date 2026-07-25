#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import tkinter as tk
from tkinter import scrolledtext, messagebox, ttk, simpledialog, filedialog
import threading
import json
import urllib.request
import urllib.error
import os
import re
import ssl
import glob

class SettingsWindow:
    """设置窗口：管理 API Key、白名单、知识库路径"""
    def __init__(self, parent, app):
        self.parent = parent
        self.app = app
        
        self.window = tk.Toplevel(parent)
        self.window.title("设置")
        self.window.geometry("550x500")
        self.window.resizable(False, False)
        self.window.transient(parent)
        self.window.grab_set()
        
        self.api_key_var = tk.StringVar(value=app.api_key)
        self.whitelist_var = tk.StringVar()
        self.kb_path_var = tk.StringVar(value=app.knowledge_base_path)
        
        # ---- 知识库路径 ----
        tk.Label(self.window, text="知识库路径:", font=("SF Pro", 11)).pack(anchor=tk.W, padx=20, pady=(15,5))
        kb_frame = tk.Frame(self.window)
        kb_frame.pack(fill=tk.X, padx=20)
        self.kb_entry = tk.Entry(kb_frame, textvariable=self.kb_path_var, width=50)
        self.kb_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        tk.Button(kb_frame, text="浏览", command=self.browse_kb).pack(side=tk.RIGHT, padx=5)
        
        # ---- API Key ----
        tk.Label(self.window, text="API Key:", font=("SF Pro", 11)).pack(anchor=tk.W, padx=20, pady=(15,5))
        api_frame = tk.Frame(self.window)
        api_frame.pack(fill=tk.X, padx=20)
        self.api_entry = tk.Entry(api_frame, textvariable=self.api_key_var, width=50, show="*")
        self.api_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.show_key = tk.BooleanVar(value=False)
        tk.Checkbutton(api_frame, text="显示", variable=self.show_key, command=self.toggle_key_visibility).pack(side=tk.RIGHT, padx=5)
        
        # ---- 白名单 ----
        tk.Label(self.window, text="白名单目录（子文件夹自动授权）:", font=("SF Pro", 11)).pack(anchor=tk.W, padx=20, pady=(15,5))
        list_frame = tk.Frame(self.window)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=5)
        self.listbox = tk.Listbox(list_frame, height=6)
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar = tk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.listbox.config(yscrollcommand=scrollbar.set)
        self.refresh_list()
        
        add_frame = tk.Frame(self.window)
        add_frame.pack(fill=tk.X, padx=20, pady=5)
        self.new_path_entry = tk.Entry(add_frame, textvariable=self.whitelist_var, width=40)
        self.new_path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        tk.Button(add_frame, text="添加", command=self.add_path).pack(side=tk.RIGHT, padx=5)
        tk.Button(add_frame, text="删除选中", command=self.remove_selected).pack(side=tk.RIGHT, padx=5)
        
        btn_frame = tk.Frame(self.window)
        btn_frame.pack(fill=tk.X, padx=20, pady=15)
        tk.Button(btn_frame, text="保存并关闭", command=self.save_and_close, width=15).pack(side=tk.RIGHT, padx=5)
        tk.Button(btn_frame, text="取消", command=self.window.destroy, width=10).pack(side=tk.RIGHT)
    
    def toggle_key_visibility(self):
        if self.show_key.get():
            self.api_entry.config(show="")
        else:
            self.api_entry.config(show="*")
    
    def browse_kb(self):
        path = filedialog.askdirectory(title="选择知识库文件夹", parent=self.window)
        if path:
            self.kb_path_var.set(path)
    
    def refresh_list(self):
        self.listbox.delete(0, tk.END)
        for path in self.app.whitelist:
            self.listbox.insert(tk.END, path)
    
    def add_path(self):
        path = self.whitelist_var.get().strip()
        if path and path not in self.app.whitelist:
            self.app.whitelist.append(path)
            self.refresh_list()
            self.whitelist_var.set("")
        elif path in self.app.whitelist:
            messagebox.showinfo("提示", "该路径已在白名单中", parent=self.window)
    
    def remove_selected(self):
        selected = self.listbox.curselection()
        if selected:
            path = self.listbox.get(selected[0])
            self.app.whitelist.remove(path)
            self.refresh_list()
    
    def save_and_close(self):
        self.app.api_key = self.api_key_var.get().strip()
        new_kb_path = self.kb_path_var.get().strip()
        if new_kb_path != self.app.knowledge_base_path:
            self.app.knowledge_base_path = new_kb_path
            self.app.load_knowledge_base()
            self.app.append_message("系统", f"知识库路径已更新: {new_kb_path}", "system")
        self.window.destroy()
        self.app.update_status()

class AddKnowledgeDialog:
    """添加知识条目对话框"""
    def __init__(self, parent, app):
        self.parent = parent
        self.app = app
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("添加知识")
        self.dialog.geometry("500x400")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        tk.Label(self.dialog, text="标题:", font=("SF Pro", 10)).pack(anchor=tk.W, padx=20, pady=(15,5))
        self.title_entry = tk.Entry(self.dialog, font=("SF Pro", 11))
        self.title_entry.pack(fill=tk.X, padx=20)
        
        tk.Label(self.dialog, text="内容:", font=("SF Pro", 10)).pack(anchor=tk.W, padx=20, pady=(10,5))
        self.content_text = tk.Text(self.dialog, height=12, font=("SF Pro", 11), wrap=tk.WORD)
        self.content_text.pack(fill=tk.BOTH, expand=True, padx=20, pady=5)
        
        btn_frame = tk.Frame(self.dialog)
        btn_frame.pack(fill=tk.X, padx=20, pady=10)
        tk.Button(btn_frame, text="保存", command=self.save_knowledge, width=10).pack(side=tk.RIGHT, padx=5)
        tk.Button(btn_frame, text="取消", command=self.dialog.destroy, width=10).pack(side=tk.RIGHT)
    
    def save_knowledge(self):
        title = self.title_entry.get().strip()
        content = self.content_text.get("1.0", tk.END).strip()
        if not title:
            messagebox.showwarning("提示", "请输入标题", parent=self.dialog)
            return
        if not content:
            messagebox.showwarning("提示", "请输入内容", parent=self.dialog)
            return
        
        kb_path = self.app.knowledge_base_path
        if not os.path.exists(kb_path):
            os.makedirs(kb_path)
        safe_title = re.sub(r'[\\/*?:"<>|]', "_", title)
        filepath = os.path.join(kb_path, f"{safe_title}.txt")
        if os.path.exists(filepath):
            if not messagebox.askyesno("提示", f"文件 {safe_title}.txt 已存在，是否覆盖？", parent=self.dialog):
                return
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        self.dialog.destroy()
        self.app.load_knowledge_base()
        self.app.append_message("系统", f"已添加知识: {title}", "system")
        self.app.update_status()

class DeepSeekAssistant:
    def __init__(self, root):
        self.root = root
        root.title("DeepSeek V4 文件助手 (知识库版)")
        root.geometry("940x720")
        
        # 数据
        self.api_key = ""
        self.whitelist = ["/Users/Shared/Work"]
        self.knowledge_base_path = os.path.expanduser("~/Documents/DeepSeekKB")
        self.knowledge_base_content = ""
        self.conversation_history = []
        self.max_history_rounds = 20
        self.max_kb_length = 4000
        
        # 创建知识库目录
        if not os.path.exists(self.knowledge_base_path):
            try:
                os.makedirs(self.knowledge_base_path)
            except:
                pass
        
        # ---- 创建UI控件（先创建所有控件，再加载知识库） ----
        self._create_ui()
        # 加载知识库（此时控件已存在）
        self.load_knowledge_base()
    
    def _create_ui(self):
        """创建所有UI控件"""
        # 顶部工具栏
        toolbar = tk.Frame(self.root)
        toolbar.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Button(toolbar, text="⚙️ 设置", command=self.open_settings, width=8).pack(side=tk.LEFT, padx=2)
        tk.Button(toolbar, text="📚 添加知识", command=self.open_add_knowledge, width=10).pack(side=tk.LEFT, padx=5)
        tk.Button(toolbar, text="🔄 刷新知识库", command=self.reload_kb, width=12).pack(side=tk.LEFT, padx=5)
        
        self.thinking_var = tk.IntVar(value=1)
        tk.Checkbutton(toolbar, text="🧠 深度思考", variable=self.thinking_var).pack(side=tk.LEFT, padx=10)
        self.search_var = tk.IntVar(value=0)
        tk.Checkbutton(toolbar, text="🔍 联网搜索", variable=self.search_var).pack(side=tk.LEFT, padx=10)
        tk.Button(toolbar, text="🗑️ 清除上下文", command=self.clear_history).pack(side=tk.LEFT, padx=10)
        
        info_frame = tk.Frame(toolbar)
        info_frame.pack(side=tk.RIGHT)
        self.whitelist_label = tk.Label(info_frame, text=f"白名单: {self.whitelist[0]}", fg="gray", font=("SF Pro", 9))
        self.whitelist_label.pack(side=tk.TOP, anchor=tk.E)
        self.kb_label = tk.Label(info_frame, text="知识库: 加载中...", fg="gray", font=("SF Pro", 8))
        self.kb_label.pack(side=tk.TOP, anchor=tk.E)
        
        # 聊天显示区
        self.chat_display = scrolledtext.ScrolledText(self.root, wrap=tk.WORD, font=("SF Mono", 12))
        self.chat_display.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        self.chat_display.config(state=tk.DISABLED)
        self.chat_display.tag_config("user", foreground="blue")
        self.chat_display.tag_config("assistant", foreground="green")
        self.chat_display.tag_config("system", foreground="gray")
        self.chat_display.tag_config("error", foreground="red")
        self.chat_display.tag_config("warning", foreground="orange")
        
        # 底部输入框
        input_frame = tk.Frame(self.root)
        input_frame.pack(fill=tk.X, padx=10, pady=5)
        self.input_box = tk.Text(input_frame, height=3, font=("SF Mono", 12))
        self.input_box.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.send_btn = tk.Button(input_frame, text="📤 发送", command=self.send_message, width=10)
        self.send_btn.pack(side=tk.RIGHT, padx=(10,0))
        self.input_box.bind("<Command-Return>", lambda e: self.send_message())
        
        # 状态栏
        self.status_var = tk.StringVar(value="就绪 | 对话轮数: 0")
        tk.Label(self.root, textvariable=self.status_var, anchor=tk.W, font=("SF Mono", 10)).pack(fill=tk.X, padx=10, pady=2)
    
    # ---------- 知识库管理 ----------
    def load_knowledge_base(self):
        """读取知识库目录下所有 .txt 和 .md 文件内容，合并为知识库文本"""
        if not os.path.exists(self.knowledge_base_path):
            self.knowledge_base_content = "（知识库目录不存在）"
            if hasattr(self, 'kb_label') and self.kb_label:
                self.kb_label.config(text=f"知识库: {self.knowledge_base_path} (目录不存在)")
            return
        files = glob.glob(os.path.join(self.knowledge_base_path, "*.txt")) + \
                glob.glob(os.path.join(self.knowledge_base_path, "*.md"))
        content_parts = []
        total_len = 0
        for filepath in files:
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    text = f.read().strip()
                if text:
                    title = os.path.basename(filepath)
                    part = f"--- {title} ---\n{text}\n\n"
                    if total_len + len(part) > self.max_kb_length:
                        remain = self.max_kb_length - total_len
                        if remain > 50:
                            part = part[:remain] + "... (截断)"
                        else:
                            break
                    content_parts.append(part)
                    total_len += len(part)
            except:
                continue
        self.knowledge_base_content = "".join(content_parts) if content_parts else "（知识库为空）"
        # 更新标签
        if hasattr(self, 'kb_label') and self.kb_label:
            self.kb_label.config(text=f"知识库: {self.knowledge_base_path} ({len(files)} 文件)")
    
    def reload_kb(self):
        self.load_knowledge_base()
        self.append_message("系统", "知识库已刷新", "system")
        self.update_status()
    
    # ---------- 界面辅助 ----------
    def append_message(self, sender, msg, tag=None):
        self.chat_display.config(state=tk.NORMAL)
        if tag:
            self.chat_display.insert(tk.END, f"{sender}: ", tag)
        else:
            self.chat_display.insert(tk.END, f"{sender}: ")
        self.chat_display.insert(tk.END, f"{msg}\n\n")
        self.chat_display.see(tk.END)
        self.chat_display.config(state=tk.DISABLED)
    
    def update_status(self):
        rounds = len([m for m in self.conversation_history if m["role"] == "user"])
        self.status_var.set(f"就绪 | 对话轮数: {rounds}")
        if self.whitelist and hasattr(self, 'whitelist_label'):
            self.whitelist_label.config(text=f"白名单: {self.whitelist[0]}")
    
    # ---------- 设置窗口 ----------
    def open_settings(self):
        SettingsWindow(self.root, self)
    
    def open_add_knowledge(self):
        AddKnowledgeDialog(self.root, self)
    
    # ---------- 清除上下文 ----------
    def clear_history(self):
        if self.conversation_history:
            self.conversation_history.clear()
            self.append_message("系统", "对话上下文已清除，开始新对话。", "system")
            self.update_status()
        else:
            self.append_message("系统", "对话上下文已是空的。", "system")
    
    # ---------- 白名单检查 ----------
    def is_path_in_whitelist(self, path):
        for dir in self.whitelist:
            if path.startswith(dir):
                return True
        return False
    
    # ---------- 发送消息 ----------
    def send_message(self):
        user_input = self.input_box.get("1.0", tk.END).strip()
        if not user_input:
            return
        self.input_box.delete("1.0", tk.END)
        self.append_message("用户", user_input, "user")
        if not self.api_key:
            self.append_message("系统", "请先点击 '设置' 输入 API Key！", "error")
            return
        
        self.conversation_history.append({"role": "user", "content": user_input})
        if len([m for m in self.conversation_history if m["role"] == "user"]) > self.max_history_rounds:
            for i, m in enumerate(self.conversation_history):
                if m["role"] == "user":
                    del self.conversation_history[i]
                    if i < len(self.conversation_history) and self.conversation_history[i]["role"] == "assistant":
                        del self.conversation_history[i]
                    break
        
        self.status_var.set("⏳ AI 思考中...")
        self.send_btn.config(state=tk.DISABLED)
        threading.Thread(target=self.call_api, daemon=True).start()
    
    # ---------- 调用 API ----------
    def call_api(self):
        thinking = bool(self.thinking_var.get())
        search = bool(self.search_var.get())
        
        kb_text = self.knowledge_base_content
        system_prompt = f"""
你是一个智能电脑助手，可以通过工具操作本地文件。

**环境限制**：
- 只能操作白名单目录（用户在软件中设置）。
- 删除、覆盖、执行外部命令等高风险操作，必须设置 "requires_authorization": true。

**知识库（仅供查阅，不可修改）**：
以下是用户提供的知识库内容，请参考这些信息回答用户的问题，但不要直接复制大段内容，而是提炼要点。
知识库内容：
{kb_text}

**响应格式规范**：
如果不需要操作文件，正常用自然语言回复。
如果需要操作文件，请在回复中**必须**包含以下 JSON 格式（可以是代码块，也可以是纯文本）：

{{
  "action": "read_file | write_file | delete_file | list_dir | move_file",
  "path": "/Users/Shared/Work/example.txt",
  "content": "新内容（仅 write_file 时使用，move_file 时为目标路径）",
  "requires_authorization": true,
  "description": "向用户展示的操作原因"
}}

**重要**：对于删除、写入、移动等高风险操作，`requires_authorization` 必须设置为 `true`。对于读取、列出目录等低风险操作，可以设置为 `false`。

请严格遵守路径安全规则，禁止使用 `..` 跳出目录。
"""
        
        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(self.conversation_history)
        
        body = {
            "model": "deepseek-v4-pro",
            "messages": messages,
            "max_tokens": 4096,
            "stream": False
        }
        if thinking:
            body["thinking"] = {"type": "enabled"}
            body["reasoning_effort"] = "high"
        if search:
            body["enable_search"] = True
        
        try:
            req = urllib.request.Request(
                "https://api.deepseek.com/chat/completions",
                data=json.dumps(body).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.api_key}"
                }
            )
            ssl_context = ssl._create_unverified_context()
            with urllib.request.urlopen(req, timeout=30, context=ssl_context) as resp:
                response = json.loads(resp.read().decode("utf-8"))
            self.root.after(0, lambda: self.process_response(response))
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8", errors="ignore")
            self.root.after(0, lambda: self.append_message("API 错误", f"HTTP {e.code}: {error_body[:300]}", "error"))
            self.root.after(0, lambda: self.status_var.set("就绪"))
            self.root.after(0, lambda: self.send_btn.config(state=tk.NORMAL))
            self.root.after(0, self.update_status)
        except Exception as e:
            if "CERTIFICATE_VERIFY_FAILED" in str(e):
                msg = ("SSL 证书验证失败。请尝试在终端运行：\n"
                       "/Applications/Python\\ 3.xx/Install\\ Certificates.command\n"
                       "（将 3.xx 替换为您的 Python 版本）")
                self.root.after(0, lambda: self.append_message("SSL 错误", msg, "error"))
            else:
                self.root.after(0, lambda: self.append_message("错误", str(e), "error"))
            self.root.after(0, lambda: self.status_var.set("就绪"))
            self.root.after(0, lambda: self.send_btn.config(state=tk.NORMAL))
            self.root.after(0, self.update_status)
    
    # ---------- 处理响应 ----------
    def process_response(self, response):
        self.status_var.set("就绪")
        self.send_btn.config(state=tk.NORMAL)
        
        try:
            if "error" in response:
                self.append_message("API 错误", json.dumps(response["error"]), "error")
                self.update_status()
                return
            
            content = response["choices"][0]["message"]["content"]
            self.append_message("助手", content, "assistant")
            self.conversation_history.append({"role": "assistant", "content": content})
            
            json_match = None
            code_block = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', content, re.DOTALL)
            if code_block:
                try:
                    json_match = json.loads(code_block.group(1))
                except:
                    pass
            if not json_match:
                start = content.find('{')
                end = content.rfind('}')
                if start != -1 and end != -1 and end > start:
                    try:
                        json_match = json.loads(content[start:end+1])
                    except:
                        pass
            
            if json_match:
                action = json_match.get("action")
                path = json_match.get("path")
                desc = json_match.get("description", "无描述")
                need_auth = json_match.get("requires_authorization", False)
                extra = json_match.get("content", "")
                
                if action and path:
                    if not self.is_path_in_whitelist(path):
                        self.append_message("安全拦截", f"路径不在白名单中，操作已拒绝。", "error")
                        self.update_status()
                        return
                    
                    if need_auth:
                        msg = f"DeepSeek 请求执行操作：\n\n"
                        msg += f"📌 动作: {action}\n"
                        msg += f"📁 路径: {path}\n"
                        msg += f"📝 说明: {desc}\n\n是否允许执行？"
                        result = messagebox.askyesno("⚠️ 操作授权", msg, parent=self.root)
                        if result:
                            self.append_message("系统", "✅ 用户已授权，正在执行操作...", "system")
                            self.execute_file_op(action, path, extra)
                        else:
                            self.append_message("系统", "⛔ 用户拒绝，操作已取消", "warning")
                    else:
                        self.execute_file_op(action, path, extra)
            
            self.update_status()
        except Exception as e:
            self.append_message("解析错误", f"处理响应时发生异常: {str(e)}", "error")
            self.update_status()
    
    # ---------- 执行文件操作 ----------
    def execute_file_op(self, action, path, content=""):
        if not self.is_path_in_whitelist(path):
            self.append_message("安全拦截", "路径不在白名单中，操作已拒绝！", "error")
            return
        
        try:
            if action == "read_file":
                if os.path.exists(path):
                    with open(path, 'r', encoding='utf-8') as f:
                        data = f.read()
                        if len(data) > 5000:
                            data = data[:5000] + "\n... (内容过长，已截断)"
                        self.append_message("📄 文件内容", data, "system")
                else:
                    self.append_message("错误", f"文件不存在: {path}", "error")
            elif action == "write_file":
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(content)
                self.append_message("系统", f"✅ 文件写入成功: {path}", "system")
            elif action == "delete_file":
                if os.path.exists(path):
                    os.remove(path)
                    self.append_message("系统", f"✅ 文件删除成功: {path}", "system")
                else:
                    self.append_message("错误", f"文件不存在: {path}", "error")
            elif action == "list_dir":
                if os.path.isdir(path):
                    items = os.listdir(path)
                    if items:
                        data = "\n".join(items)
                        if len(data) > 5000:
                            data = data[:5000] + "\n... (内容过长，已截断)"
                        self.append_message("📂 目录列表", data, "system")
                    else:
                        self.append_message("📂 目录列表", "（空目录）", "system")
                else:
                    self.append_message("错误", f"目录不存在或不是文件夹: {path}", "error")
            elif action == "move_file":
                dest = content
                if not dest:
                    self.append_message("错误", "移动操作缺少目标路径", "error")
                    return
                os.rename(path, dest)
                self.append_message("系统", f"✅ 文件已移动: {path} -> {dest}", "system")
            else:
                self.append_message("系统", f"⚠️ 未知操作: {action}", "warning")
        except Exception as e:
            self.append_message("异常", f"执行 {action} 失败: {str(e)}", "error")

if __name__ == "__main__":
    root = tk.Tk()
    app = DeepSeekAssistant(root)
    root.mainloop()