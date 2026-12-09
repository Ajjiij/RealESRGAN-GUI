import os
import threading
from queue import Queue, Empty
import customtkinter as ctk
from tkinter import filedialog
from task import RealESRGANTask
from tkinterdnd2 import TkinterDnD, DND_FILES
import ctypes
from ctypes import wintypes
import ctkmessagebox2 as messagebox

class RealESRGANApp(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.progress_bar_queue = Queue()
        self.input_path = ''
        self.output_path = ''
        self.model = ''
        self.scale = ''
        self.worker_proc = None
        self.paused = False
        self.realESRGANtask = RealESRGANTask(self.input_path, self.output_path, self.model, self.scale, self.progress_bar_queue)

        self.title('RealESRGAN GUI')
        self.width = 750
        self.height = 550

        TkinterDnD.require(self)

        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # 菜单栏
        self.menu_bar = ctk.CTkFrame(self, fg_color='transparent',height=50)
        self.menu_bar.grid(row=0, column=0, sticky="w")

        # 可直接拖拽文件的子容器
        self.main_frame = ctk.CTkFrame(self, fg_color='#fff')
        self.main_frame.grid(row=1, column=0, sticky="nsew")

        self.main_frame.drop_target_register(DND_FILES)
        self.main_frame.dnd_bind('<<Drop>>', self.on_drop)

        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(5, weight=1)

        # 文件路径和浏览文件按钮子容器
        self.input_file_frame = ctk.CTkFrame(self.main_frame, fg_color='transparent')
        self.input_file_frame.grid(row=0, column=0, sticky='nsew', pady=(30,0))

        self.input_file_frame.grid_columnconfigure(0, weight=0)
        self.input_file_frame.grid_columnconfigure(1, weight=1)
        self.input_file_frame.grid_columnconfigure(2, weight=0)

        # 输入：
        self.input_file_label = ctk.CTkLabel(self.input_file_frame, text='输入:', font=("Microsoft YaHei", 14))
        self.input_file_label.grid(row=0, column=0, sticky="nw", padx=(30,10))

        # 文件路径
        self.file_entry = ctk.CTkEntry(self.input_file_frame, placeholder_text='选择文件')
        self.file_entry.grid(row=0, column=1, sticky="new")

        # 浏览文件按钮
        self.select_file_btn = ctk.CTkButton(self.input_file_frame, text='浏览...', width=100, command=self.on_click)
        self.select_file_btn.grid(row=0, column=2, padx=(30,50))

        # 保存路径和浏览路径按钮字容器
        self.output_file_frame = ctk.CTkFrame(self.main_frame, fg_color='transparent')
        self.output_file_frame.grid(row=1, column=0, sticky='nsew', pady=(30,0))

        self.output_file_frame.grid_columnconfigure(0, weight=0)
        self.output_file_frame.grid_columnconfigure(1, weight=1)
        self.output_file_frame.grid_columnconfigure(2, weight=0)

        # 输出：
        self.output_file_label = ctk.CTkLabel(self.output_file_frame, text='输出:', font=("Microsoft YaHei", 14))
        self.output_file_label.grid(row=0, column=0, sticky="nw", padx=(30,10))

        # 保存路径
        self.save_entry = ctk.CTkEntry(self.output_file_frame, placeholder_text='选择保存位置')
        self.save_entry.grid(row=0, column=1, sticky="new")

        # 保存按钮
        self.save_btn = ctk.CTkButton(self.output_file_frame, text='浏览...', width=100, command=self.select_output_path)
        self.save_btn.grid(row=0, column=2, padx=(30,50))

        # 模型选择下拉框、后缀名容器
        self.models_extension_frame = ctk.CTkFrame(self.main_frame, fg_color='transparent')
        self.models_extension_frame.grid(row=2, column=0, sticky='nsew', pady=(30,0))

        self.models_extension_frame.grid_columnconfigure(0, weight=0)
        self.models_extension_frame.grid_columnconfigure(1, weight=1)

        # 模型：
        self.models_label = ctk.CTkLabel(self.models_extension_frame, text='模型:', font=("Microsoft YaHei", 14))
        self.models_label.grid(row=0, column=0, sticky="nw", padx=(30, 10))

        # 模型选择下拉框
        self.models = self.get_models_list()
        self.select_model_var = ctk.StringVar(value=self.models[0])
        self.option_menu = ctk.CTkOptionMenu(
            self.models_extension_frame,
            values=self.models,
            variable=self.select_model_var,
            command=self.set_model,
        )
        self.option_menu.set(self.models[0])
        self.option_menu.grid(row=0, column=1,sticky='nw')

        self.set_model(self.select_model_var.get())

        # 进度条子容器
        self.progress_bar_frame = ctk.CTkFrame(self.main_frame, fg_color='transparent')
        self.progress_bar_frame.grid(row=3, column=0, sticky='nsew', pady=(30,0))

        self.progress_bar_frame.grid_columnconfigure(0, weight=0)
        self.progress_bar_frame.grid_columnconfigure(1, weight=1)

        # 进度：
        self.progress_label = ctk.CTkLabel(self.progress_bar_frame, text='进度:', font=("Microsoft YaHei", 14))
        self.progress_label.grid(row=0, column=0, sticky="nw", padx=(30, 10))

        # 进度条：
        self.progress_bar = ctk.CTkProgressBar(
            self.progress_bar_frame,
            mode="determinate",
            progress_color="#0081f2",
            fg_color="#ffffff",
            height=20,
            border_width=1,
            corner_radius=2
        )

        self.progress_bar.set(0)
        self.progress_bar.grid(row=0, column=1, sticky='new', padx=(0,50))

        # 输出日志容器
        self.logs_frame = ctk.CTkFrame(self.main_frame, fg_color='transparent')
        self.logs_frame.grid(row=4, column=0, sticky='nsew', pady=(30, 0))

        self.logs_frame.grid_columnconfigure(0, weight=1)

        # 输出日志
        self.logs_text = ctk.CTkTextbox(
            self.logs_frame,
            width=500,
            height=150,
            corner_radius=10,
            text_color="black",
            fg_color='gray92',
            font=("Microsoft YaHei", 13),
            wrap="word",
            state='disabled'
        )
        self.logs_text.grid(row=0, column=0, sticky='nsew', padx=(40, 40))

        # 开始按钮子容器
        self.start_btn_frame = ctk.CTkFrame(self.main_frame, fg_color='transparent')
        self.start_btn_frame.grid(row=5, column=0, sticky='nsew', pady=(40, 0))

        self.start_btn_frame.grid_columnconfigure(0, weight=1)
        self.start_btn_frame.grid_columnconfigure(1, weight=0)
        self.start_btn_frame.grid_columnconfigure(2, weight=0)

        # 暂停按钮
        self.suspend_btn = ctk.CTkButton(self.start_btn_frame,
                                         text='暂停',
                                         text_color='black',
                                         fg_color='#fff',
                                         border_width=1,
                                         width=100,
                                         command=self.suspend
                                         )

        # 继续按钮
        self.resume_btn = ctk.CTkButton(self.start_btn_frame, text='继续', width=100, command=self.resume)

        # 开始按钮
        self.start_btn = ctk.CTkButton(self.start_btn_frame, text='开始', width=100, command=self.start_task)
        self.start_btn.grid(row=0, column=2,sticky='new', padx=(10,50))

        self.center_window()

    def center_window(self):
        self.withdraw()
        self.geometry(f"{self.width}x{self.height}")
        self.update()

        user32 = ctypes.windll.user32
        hwnd = user32.GetParent(self.winfo_id()) or self.winfo_id()

        r = wintypes.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(r))
        # 窗口宽、高
        fw, fh = r.right - r.left, r.bottom - r.top
        # 屏幕宽、高
        sw, sh = user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
        self.geometry(f"+{(sw - fw) // 2}+{(sh - fh) // 2}")

        self.deiconify()

    # 拖拽
    def on_drop(self,event):
        file = self.tk.splitlist(event.data)
        self.file_entry.delete(0, 'end')
        self.file_entry.insert(0, file[0])
        self.realESRGANtask.input_path = file[0]

    # 点击
    def on_click(self):
        self.input_path = filedialog.askopenfilename(
            title='选择文件',
            filetypes=[
                ('图片文件', '*.jpg *.jpeg *.png *.bmp *.gif'),
                ('JPEG 图片', '*.jpg *.jpeg'),
                ('PNG 图片', '*.png'),
                ('所有文件', '*.*')
            ]
        )
        if self.input_path:
            self.file_entry.delete(0, 'end')
            self.file_entry.insert(0, self.input_path)
            self.realESRGANtask.input_path = self.input_path

    def select_output_path(self):
        self.output_path = filedialog.askdirectory(title='请选择保存路径')
        self.save_entry.delete(0, 'end')
        self.save_entry.insert(0, self.output_path)
        self.realESRGANtask.output_path = self.output_path

    def get_models_list(self) -> list:
        models = os.listdir('models')
        for i in range(len(models)):
            models[i] = models[i].split('.')[0]
        models = list(dict.fromkeys(models))
        return models

    def set_model(self, selected_model: str):
        self.realESRGANtask.model = selected_model

    def start_task(self):
        if self.file_entry.get():
            self.start_btn.configure(state='disabled')
            self.suspend_btn.grid(row=0, column=1,sticky='new')
            if os.path.isdir(self.file_entry.get()):
                self.progress_bar.set(0)
                t = threading.Thread(
                    target=self.realESRGANtask.run_batch
                )
                t.start()
                self.check_thread(t)
                self.after(100, self.poll_process)

            elif self.file_entry.get().split('/')[-1].split('.')[-1] not in ['jpg', 'jpeg', 'png', 'bmp', 'gif']:
                self.show_warning()

            elif self.file_entry.get().split('/')[-1].split('.')[-1] in ['jpg', 'jpeg', 'png', 'bmp']:
                self.progress_bar.set(0)
                t = threading.Thread(
                    target=self.realESRGANtask.run_single
                )
                t.start()
                self.check_thread(t)
                self.after(100,self.poll_process)

            elif self.file_entry.get().split('/')[-1].split('.')[-1] in ['gif']:
                self.progress_bar.set(0)
                t = threading.Thread(
                    target=self.realESRGANtask.run_gif
                )
                t.start()
                self.check_thread(t)
                self.after(100, self.poll_process)

    def poll_process(self):
        finished = False

        for i in range(30):
            try:
                process_log, process_num = self.progress_bar_queue.get_nowait()
            except Empty:
                break

            self.progress_bar.set(process_num)

            if process_log == '100.00%':
                self.logs_text.configure(state='normal')
                self.logs_text.insert("end", 'done')
                self.logs_text.configure(state='disabled')
                self.logs_text.see("end")
                finished = True
                break

            if not process_log.strip().endswith('%'):
                self.logs_text.configure(state='normal')
                self.logs_text.insert("end", process_log)
                self.logs_text.configure(state='disabled')

        if self.logs_text.get("1.0", "end").strip():
            self.logs_text.see("end")
        self.update_idletasks()

        if not finished:
            self.after(50, self.poll_process)

    def show_warning(self):
        messagebox.showwarning(title="警告", message="仅支持图片文件", master=self)

    def suspend(self):
        if not self.paused:
            self.realESRGANtask.proc.suspend()
            self.paused = True
        self.suspend_btn.grid_forget()
        self.resume_btn.grid(row=0, column=1, sticky='new')

    def resume(self):
        if self.paused:
            self.realESRGANtask.proc.resume()
            self.paused = False
        self.resume_btn.grid_forget()
        self.suspend_btn.grid(row=0, column=1, sticky='new')

    def check_thread(self, t: threading.Thread):
        if t.is_alive():
            self.after(100, self.check_thread, t)
        else:
            self.start_btn.configure(state='normal')
            self.suspend_btn.grid_forget()