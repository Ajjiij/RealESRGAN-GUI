import os
import threading
import webbrowser
from queue import Queue, Empty
import customtkinter as ctk
from PIL import Image
from tkinter import TclError, filedialog
from task import RealESRGANTask
from tkinterdnd2 import TkinterDnD, DND_FILES
import ctypes
from ctypes import wintypes
import ctkmessagebox3 as messagebox
from tab_bar import TabBar
from i18n import I18N
from config import load_config, save_config
import tempfile
import subprocess
import re
from paths import BASE_DIR, MODELS_DIR, EXE

APP_VERSION = '1.0.0'
ASSETS_DIR = os.path.join(os.path.dirname(__file__), 'assets')

NO_UPSCALING = 'no_upscaling'

_LANG_LABEL = {'zh_CN': '简体中文', 'en_US': 'English'}
_LABEL_LANG = {'简体中文': 'zh_CN', 'English': 'en_US'}

_APPEARANCE_LABEL = {'System': '跟随系统', 'Light': '浅色', 'Dark': '深色'}
_LABEL_APPEARANCE = {'跟随系统': 'System', '浅色': 'Light', '深色': 'Dark'}

class RealESRGANApp(ctk.CTk):

    def __init__(self):
        super().__init__()

        if os.name == 'nt':
            try:
                self.iconbitmap(os.path.join(ASSETS_DIR, 'butterfly.ico'))
            except TclError:
                # 资源缺失或损坏时仍允许启动。
                pass

        self.config = load_config()
        self.i18n = I18N(self.config.get('language', 'zh_CN'))
        self.progress_bar_queue = Queue()
        self.input_path = ''
        self.output_path = ''
        self.model = self.config.get('model', 'realesr-animevideov3-x2')
        self.appearance = self.config.get('appearance', 'System')
        self.tta = self.config.get('tta', False)
        self.open_output_folder = self.config.get('open_output_folder', False)
        self.scale = ''
        self.output_format = 'auto'
        self.gpu = 'auto'
        self.gpus = []
        self.tile_size = self.config.get('tile_size', '0')
        self.worker_proc = None
        self.paused = False
        self.languages = ['简体中文', 'English']
        self.realESRGANtask = RealESRGANTask(
            self.input_path,
            self.output_path,
            self.model,
            self.scale,
            self.progress_bar_queue,
            self.output_format,
            self.gpu,
            self.tta,
            self.open_output_folder,
            self.tile_size)
        self.refresh_gpus()

        self.title('RealESRGAN GUI')
        self.width = 620
        self.height = 500

        TkinterDnD.require(self)

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.tabview = TabBar(self)
        self.tabview.grid(row=0, column=0, sticky='nsew')

        # 放大页标签
        upscale_tab = self.tabview.add('Upscale')
        self.i18n.bind(self.tabview.buttons['Upscale'], 'Upscale')
        upscale_tab.grid_columnconfigure(0, weight=1)
        upscale_tab.grid_rowconfigure(0, weight=1)

        # 设置页标签
        settings_tab = self.tabview.add('Settings')
        self.i18n.bind(self.tabview.buttons['Settings'], 'Settings')
        settings_tab.grid_columnconfigure(0, weight=1)
        settings_tab.grid_rowconfigure(0, weight=1)

        # 关于页标签
        about_tab = self.tabview.add('About')
        self.i18n.bind(self.tabview.buttons['About'], 'About')
        about_tab.grid_columnconfigure(0, weight=1)
        about_tab.grid_rowconfigure(0, weight=1)

        # 可直接拖拽文件的子容器
        self.upscale_main_frame = ctk.CTkFrame(upscale_tab, fg_color=('#ffffff', '#1e1e1e'))
        self.upscale_main_frame.grid(row=0, column=0, sticky='nsew')

        self.upscale_main_frame.drop_target_register(DND_FILES)
        self.upscale_main_frame.dnd_bind('<<Drop>>', self.on_drop)

        self.upscale_main_frame.grid_columnconfigure(0, weight=1)
        self.upscale_main_frame.grid_rowconfigure(5, weight=1)

        # 文件路径和浏览文件按钮子容器
        self.input_file_frame = ctk.CTkFrame(self.upscale_main_frame, fg_color='transparent')
        self.input_file_frame.grid(row=0, column=0, sticky='nsew', pady=(20, 0))

        self.input_file_frame.grid_columnconfigure(0, weight=0)
        self.input_file_frame.grid_columnconfigure(1, weight=1)
        self.input_file_frame.grid_columnconfigure(2, weight=0)

        # 输入：
        self.input_file_label = ctk.CTkLabel(
            self.input_file_frame,
            text=self.i18n.t('Input'),
            font=('Microsoft YaHei', 14),
            width=60,
            anchor='w')
        self.i18n.bind(self.input_file_label, 'Input', attr='text')
        self.input_file_label.grid(row=0, column=0, sticky='nw', padx=(30,0))

        # 文件路径
        self.file_entry = ctk.CTkEntry(self.input_file_frame, placeholder_text=self.i18n.t('SelectFile'))
        self.i18n.bind(self.file_entry, 'SelectFile', attr='placeholder_text')
        self.file_entry.grid(row=0, column=1, sticky='new')

        # 浏览文件按钮
        self.select_file_btn = ctk.CTkButton(
            self.input_file_frame,
            fg_color='#0081f2',
            hover_color='#00529a',
            text=self.i18n.t('Browse'),
            width=90,
            command=self.on_click)
        self.i18n.bind(self.select_file_btn, 'Browse', attr='text')
        self.select_file_btn.grid(row=0, column=2, padx=(25, 50))

        # 保存路径和浏览路径按钮字容器
        self.output_file_frame = ctk.CTkFrame(self.upscale_main_frame, fg_color='transparent')
        self.output_file_frame.grid(row=1, column=0, sticky='nsew', pady=(20, 0))

        self.output_file_frame.grid_columnconfigure(0, weight=0)
        self.output_file_frame.grid_columnconfigure(1, weight=1)
        self.output_file_frame.grid_columnconfigure(2, weight=0)

        # 输出：
        self.output_file_label = ctk.CTkLabel(
            self.output_file_frame,
            text=self.i18n.t('Output'),
            font=('Microsoft YaHei', 14),
            width=60,
            anchor='w')
        self.i18n.bind(self.output_file_label, 'Output', attr='text')
        self.output_file_label.grid(row=0, column=0, sticky='nw', padx=(30,0))

        # 保存路径
        self.save_entry = ctk.CTkEntry(self.output_file_frame, placeholder_text=self.i18n.t('SelectSaveLocation'))
        self.i18n.bind(self.save_entry, 'SelectSaveLocation', attr='placeholder_text')
        self.save_entry.grid(row=0, column=1, sticky='new')

        # 保存按钮
        self.save_btn = ctk.CTkButton(
            self.output_file_frame,
            text=self.i18n.t('Browse'),
            fg_color='#0081f2',
            hover_color='#00529a',
            width=90,
            command=self.select_output_path)
        self.i18n.bind(self.save_btn, 'Browse', attr='text')
        self.save_btn.grid(row=0, column=2, padx=(25, 50))

        # 模型选择下拉框、文件格式容器
        self.models_format_frame = ctk.CTkFrame(self.upscale_main_frame, fg_color='transparent')
        self.models_format_frame.grid(row=2, column=0, sticky='nsew', pady=(20, 0))

        self.models_format_frame.grid_columnconfigure(0, weight=0)
        self.models_format_frame.grid_columnconfigure(5, weight=1)

        # 模型：
        self.models_label = ctk.CTkLabel(
            self.models_format_frame,
            text=self.i18n.t('Model'),
            font=('Microsoft YaHei', 14),
            width=60,
            anchor='w')
        self.i18n.bind(self.models_label, 'Model', attr='text')
        self.models_label.grid(row=0, column=0, sticky='nw', padx=(30, 0))

        # 模型选择下拉框
        self.models = self.get_models_list()
        self.models.insert(0, self.i18n.t('NoUpscaling'))
        self.select_model_var = ctk.StringVar(value=self.model_to_display(self.model))
        self.models_option_menu = ctk.CTkOptionMenu(
            self.models_format_frame,
            values=self.models,
            fg_color='#0081f2',
            button_color='#006ac6',
            button_hover_color='#00529a',
            variable=self.select_model_var,
            command=self.set_model,
        )
        self.models_option_menu.grid(row=0, column=1, sticky='nw', padx=(0,20))

        self.set_model(self.select_model_var.get())

        # 格式：
        self.format_label = ctk.CTkLabel(
            self.models_format_frame,
            text=self.i18n.t('Format'),
            font=('Microsoft YaHei', 14),
            width=20,
            anchor='w')
        self.i18n.bind(self.format_label, 'Format', attr='text')
        self.format_label.grid(row=0, column=2, sticky='nw', padx=(10, 0))

        # 选择输出文件格式
        self.format_var = ctk.StringVar(value='auto')

        self.original_radio = ctk.CTkRadioButton(
            self.models_format_frame,
            text=self.i18n.t('OriginalFormat'),
            fg_color='#0081f2',
            hover_color='#00529a',
            width=70,
            variable=self.format_var,
            value='auto',
            command=self.set_format
        )
        self.i18n.bind(self.original_radio, 'OriginalFormat', attr='text')
        self.original_radio.grid(row=0, column=3, sticky='nw')

        self.png_radio = ctk.CTkRadioButton(
            self.models_format_frame,
            text='PNG',
            fg_color='#0081f2',
            hover_color='#00529a',
            width=70,
            variable=self.format_var,
            value='png',
            command=self.set_format
        )
        self.png_radio.grid(row=0, column=4, sticky='nw', padx=(10, 0))

        self.jpg_radio = ctk.CTkRadioButton(
            self.models_format_frame,
            text='JPG',
            fg_color='#0081f2',
            hover_color='#00529a',
            width=70,
            variable=self.format_var,
            value='jpg',
            command=self.set_format
        )
        self.jpg_radio.grid(row=0, column=5, sticky='nw', padx=(10, 0))

        self.webp_radio = ctk.CTkRadioButton(
            self.models_format_frame,
            text='WEBP',
            fg_color='#0081f2',
            hover_color='#00529a',
            width=70,
            variable=self.format_var,
            value='webp',
            command=self.set_format
        )
        self.webp_radio.grid(row=1, column=3, sticky='nw')

        self.gif_radio = ctk.CTkRadioButton(
            self.models_format_frame,
            text='GIF',
            fg_color='#0081f2',
            hover_color='#00529a',
            width=70,
            variable=self.format_var,
            value='gif',
            command=self.set_format
        )
        self.gif_radio.grid(row=1, column=4, sticky='nw', padx=(10, 0))

        # 进度条子容器
        self.progress_bar_frame = ctk.CTkFrame(self.upscale_main_frame, fg_color='transparent')
        self.progress_bar_frame.grid(row=3, column=0, sticky='nsew', pady=(20,0))

        self.progress_bar_frame.grid_columnconfigure(0, weight=0)
        self.progress_bar_frame.grid_columnconfigure(1, weight=1)

        # 进度：
        self.progress_label = ctk.CTkLabel(
            self.progress_bar_frame,
            text=self.i18n.t('Progress'),
            font=('Microsoft YaHei', 14),
            width=60,
            anchor='w'
        )
        self.i18n.bind(self.progress_label, 'Progress', attr='text')
        self.progress_label.grid(row=0, column=0, sticky='nw', padx=(30, 0))

        # 进度条：
        self.progress_bar = ctk.CTkProgressBar(
            self.progress_bar_frame,
            mode='determinate',
            progress_color='#0081f2',
            fg_color=('#ffffff', '#1e1e1e'),
            height=20,
            border_width=1,
            corner_radius=2
        )

        self.progress_bar.set(0)
        self.progress_bar.grid(row=0, column=1, sticky='new', padx=(0, 50))

        # 输出日志容器
        self.logs_frame = ctk.CTkFrame(self.upscale_main_frame, fg_color='transparent')
        self.logs_frame.grid(row=4, column=0, sticky='nsew', pady=(20, 0))

        self.logs_frame.grid_columnconfigure(0, weight=1)

        # 输出日志
        self.logs_text = ctk.CTkTextbox(
            self.logs_frame,
            width=500,
            height=150,
            corner_radius=10,
            text_color=('#1f1f1f', '#e6e6e6'),
            fg_color=('#f5f5f5', '#1a1a1a'),
            font=('Microsoft YaHei', 13),
            wrap='word',
            state='disabled'
        )
        self.logs_text.grid(row=0, column=0, sticky='nsew', padx=(40, 40))

        # 开始按钮子容器
        self.start_btn_frame = ctk.CTkFrame(self.upscale_main_frame, fg_color='transparent')
        self.start_btn_frame.grid(row=5, column=0, sticky='nsew', pady=(30, 0))

        self.start_btn_frame.grid_columnconfigure(0, weight=1)
        self.start_btn_frame.grid_columnconfigure(1, weight=0)
        self.start_btn_frame.grid_columnconfigure(2, weight=0)

        # 暂停按钮
        self.suspend_btn = ctk.CTkButton(
            self.start_btn_frame,
            text=self.i18n.t('Suspend'),
            text_color=('#1a1a1a', '#e8e8e8'),
            fg_color=('#ffffff', '#1e1e1e'),
            hover_color='#00529a',
            border_width=1,
            width=100,
            command=self.suspend
        )
        self.i18n.bind(self.suspend_btn, 'Suspend', attr='text')

        # 继续按钮
        self.resume_btn = ctk.CTkButton(
            self.start_btn_frame,
            text=self.i18n.t('Resume'),
            width=100,
            fg_color='#0081f2',
            hover_color='#00529a',
            command=self.resume)
        self.i18n.bind(self.resume_btn, 'Resume', attr='text')

        # 开始按钮
        self.start_btn = ctk.CTkButton(
            self.start_btn_frame,
            text=self.i18n.t('Start'),
            fg_color='#0081f2',
            hover_color='#00529a',
            width=100,
            command=self.start_task)
        self.i18n.bind(self.start_btn, 'Start', attr='text')
        self.start_btn.grid(row=0, column=2,sticky='new', padx=(10,50))

        # ============================================================
        # 设置页容器
        self.settings_main_frame = ctk.CTkFrame(settings_tab, fg_color=('#ffffff', '#1e1e1e'))
        self.settings_main_frame.grid(row=0, column=0, sticky='nsew')

        self.settings_main_frame.grid_rowconfigure(5, weight=1)
        self.settings_main_frame.grid_columnconfigure(1, weight=1)

        # 选择GPU容器
        self.gpu_frame = ctk.CTkFrame(self.settings_main_frame, fg_color='transparent')
        self.gpu_frame.grid(row=0, column=0, sticky='nsew', padx=30, pady=10)

        self.gpu_frame.grid_rowconfigure(2, weight=1)
        self.gpu_frame.grid_columnconfigure(1, weight=1)

        # 选择GPU：
        self.gpu_label = ctk.CTkLabel(
            self.gpu_frame,
            text=self.i18n.t('GPU'),
            font=('Microsoft YaHei', 14),
            width=20,
            anchor='w')
        self.i18n.bind(self.gpu_label, 'GPU', attr='text')
        self.gpu_label.grid(row=0, column=0, sticky='nw')

        # 选择GPU
        self.select_gpu_var = ctk.StringVar(value='Auto')
        self.gpus_option_menu = ctk.CTkOptionMenu(
            self.gpu_frame,
            values=self.gpus,
            variable=self.select_gpu_var,
            fg_color='#0081f2',
            button_color='#006ac6',
            button_hover_color='#00529a',
            corner_radius=5,
            command=self.set_gpu,
        )
        self.gpus_option_menu.grid(row=1, column=0, sticky='nw')

        # 拆分大小容器
        self.tile_size_frame = ctk.CTkFrame(self.settings_main_frame, fg_color='transparent')
        self.tile_size_frame.grid(row=1, column=0, sticky='nsew', padx=30, pady=(0, 10))

        self.tile_size_frame.grid_rowconfigure(2, weight=1)
        self.tile_size_frame.grid_columnconfigure(1, weight=1)

        # 拆分大小：
        self.tile_size_label = ctk.CTkLabel(
            self.tile_size_frame,
            text=self.i18n.t('TileSize'),
            font=('Microsoft YaHei', 14),
            width=20,
            anchor='w')
        self.i18n.bind(self.tile_size_label, 'TileSize', attr='text')
        self.tile_size_label.grid(row=0, column=0, sticky='nw')

        # 拆分大小
        self.size_list = ['Auto', '32', '64', '128', '256', '512', '1024', '2048', '4096']
        self.select_tile_size_var = ctk.StringVar(value=self.tile_size)
        self.tile_size_option_menu = ctk.CTkOptionMenu(
            self.tile_size_frame,
            values=self.size_list,
            variable=self.select_tile_size_var,
            fg_color='#0081f2',
            button_color='#006ac6',
            button_hover_color='#00529a',
            corner_radius=5,
            command=self.set_tile_size,
        )
        self.tile_size_option_menu.grid(row=1, column=0, sticky='nw')

        # TTA模式容器
        self.tta_frame = ctk.CTkFrame(self.settings_main_frame, fg_color='transparent')
        self.tta_frame.grid(row=2, column=0, sticky='nsew', padx=30, pady=10)

        self.tta_frame.grid_rowconfigure(1, weight=1)
        self.tta_frame.grid_columnconfigure(1, weight=1)

        # 开启/关闭TTA模式
        self.tta_var = ctk.BooleanVar(value=self.tta)
        self.tta_switch = ctk.CTkSwitch(
            self.tta_frame,
            text=self.i18n.t('EnableTTA'),
            progress_color=('#0081f2', '#2f7de0'),
            border_width=0,
            variable=self.tta_var,
            onvalue=True,
            offvalue=False,
            command=self.set_tta
        )
        self.i18n.bind(self.tta_switch, 'EnableTTA', attr='text')
        self.tta_switch.grid(row=1, column=0, sticky='nw')

        # 完成后是否打开输出目录容器
        self.open_output_folder_frame = ctk.CTkFrame(self.settings_main_frame, fg_color='transparent')
        self.open_output_folder_frame.grid(row=3, column=0, sticky='nsew', padx=30, pady=10)

        self.open_output_folder_frame.grid_rowconfigure(1, weight=1)
        self.open_output_folder_frame.grid_columnconfigure(1, weight=1)

        # 开启/关闭完成后打开输出目录
        self.open_output_folder_var = ctk.BooleanVar(value=self.open_output_folder)
        self.open_output_folder_switch = ctk.CTkSwitch(
            self.open_output_folder_frame,
            text=self.i18n.t('OpenOutputFolder'),
            progress_color=('#0081f2', '#2f7de0'),
            border_width=0,
            variable=self.open_output_folder_var,
            onvalue=True,
            offvalue=False,
            command=self.set_open_output_folder
        )
        self.i18n.bind(self.open_output_folder_switch, 'OpenOutputFolder', attr='text')
        self.open_output_folder_switch.grid(row=1, column=0, sticky='nw')

        # 选择语言容器
        self.language_frame = ctk.CTkFrame(self.settings_main_frame, fg_color='transparent')
        self.language_frame.grid(row=4, column=0, sticky='nsew', padx=30, pady=(0, 10))

        self.language_frame.grid_rowconfigure(2, weight=1)
        self.language_frame.grid_columnconfigure(1, weight=1)

        # 选择语言：
        self.language_label = ctk.CTkLabel(
            self.language_frame,
            text=self.i18n.t('SelectLanguage'),
            font=('Microsoft YaHei', 14),
            width=20,
            anchor='w')
        self.i18n.bind(self.language_label, 'SelectLanguage', attr='text')
        self.language_label.grid(row=0, column=0, sticky='nw')

        # 语言选择下拉框
        self.select_language_var = ctk.StringVar(value=_LANG_LABEL[self.i18n.lang])
        self.languages_option_menu = ctk.CTkOptionMenu(
            self.language_frame,
            values=self.languages,
            variable=self.select_language_var,
            fg_color='#0081f2',
            button_color='#006ac6',
            button_hover_color='#00529a',
            width=150,
            corner_radius=5,
            command=self.set_language,
        )
        self.languages_option_menu.grid(row=1, column=0, sticky='nw')

        # 主题容器
        self.appearance_frame = ctk.CTkFrame(self.settings_main_frame, fg_color='transparent')
        self.appearance_frame.grid(row=5, column=0, sticky='nsew', padx=30, pady=(0, 10))

        self.appearance_frame.grid_rowconfigure(1, weight=1)
        self.appearance_frame.grid_columnconfigure(3, weight=1)

        # 主题：
        self.theme_label = ctk.CTkLabel(
            self.appearance_frame,
            text=self.i18n.t('Theme'),
            font=('Microsoft YaHei', 14),
            width=20,
            anchor='w')
        self.i18n.bind(self.theme_label, 'Theme', attr='text')
        self.theme_label.grid(row=0, column=0, sticky='nw')

        # 主题
        self.appearance_var = ctk.StringVar(value=self.appearance)

        self.system_radio = ctk.CTkRadioButton(
            self.appearance_frame,
            text=self.i18n.t('System'),
            fg_color='#0081f2',
            hover_color='#00529a',
            width=40,
            variable=self.appearance_var,
            value='System',
            command=self.set_appearance
        )
        self.i18n.bind(self.system_radio, 'System', attr='text')
        self.system_radio.grid(row=1, column=0, sticky='nw')

        self.light_radio = ctk.CTkRadioButton(
            self.appearance_frame,
            text=self.i18n.t('Light'),
            fg_color='#0081f2',
            hover_color='#00529a',
            width=40,
            variable=self.appearance_var,
            value='Light',
            command=self.set_appearance
        )
        self.i18n.bind(self.light_radio, 'Light', attr='text')
        self.light_radio.grid(row=1, column=1, sticky='nw', padx=10)

        self.dark_radio = ctk.CTkRadioButton(
            self.appearance_frame,
            text=self.i18n.t('Dark'),
            fg_color='#0081f2',
            hover_color='#00529a',
            width=40,
            variable=self.appearance_var,
            value='Dark',
            command=self.set_appearance
        )
        self.i18n.bind(self.dark_radio, 'Dark', attr='text')
        self.dark_radio.grid(row=1, column=2, sticky='nw', padx=10)

        # ============================================================
        # 关于页容器
        self.about_main_frame = ctk.CTkFrame(about_tab, fg_color=('#ffffff', '#1e1e1e'))
        self.about_main_frame.grid(row=0, column=0, sticky='nsew')

        self.about_main_frame.grid_rowconfigure(6, weight=1)
        self.about_main_frame.grid_columnconfigure(0, weight=1)

        logo_path = os.path.join(ASSETS_DIR, 'butterfly.png')
        try:
            with Image.open(logo_path) as image:
                logo = ctk.CTkImage(light_image=image.convert('RGBA'), size=(120, 96))
        except OSError:
            # 缺少图片资源时保留原有标题间距。
            title_padding = (20, 0)
        else:
            self.logo_label = ctk.CTkLabel(self.about_main_frame, text='', image=logo)
            self.logo_label.grid(row=0, column=0, pady=(12, 6))
            title_padding = 0

        self.name_label = ctk.CTkLabel(
            self.about_main_frame,
            text='RealESRGAN-GUI',
            font=('Microsoft YaHei', 24, 'bold'),
            )
        self.name_label.grid(row=1, column=0, pady=title_padding)

        self.version_label = ctk.CTkLabel(
            self.about_main_frame,
            text=APP_VERSION,
            font=('Microsoft YaHei', 13),
        )
        self.version_label.grid(row=2, column=0)

        self.author_label = ctk.CTkLabel(
            self.about_main_frame,
            text='By RikkaNotFound',
            font=('Microsoft YaHei', 12)
        )
        self.author_label.grid(row=3, column=0)

        self.info_frame = ctk.CTkFrame(self.about_main_frame, fg_color='transparent')
        self.info_frame.grid(row=4, column=0, padx=30)

        self.info_frame.grid_rowconfigure(1, weight=1)
        self.info_frame.grid_columnconfigure(1, weight=1)

        self.info_label = ctk.CTkLabel(
            self.info_frame,
            text=self.i18n.t('Info'),
            font=('Microsoft YaHei', 14),
        )
        self.i18n.bind(self.info_label, 'Info', attr='text')
        self.info_label.grid(row=0, column=0)

        self.btn_frame = ctk.CTkFrame(self.about_main_frame, fg_color='transparent')
        self.btn_frame.grid(row=5, column=0, padx=30)

        self.btn_frame.grid_rowconfigure(1, weight=1)
        self.btn_frame.grid_columnconfigure(3, weight=1)

        self.view_source_code_btn = ctk.CTkButton(
            self.btn_frame,
            text=self.i18n.t('ViewSourceCode'),
            fg_color='#0081f2',
            hover_color='#00529a',
            height=35,
            width=120,
            corner_radius=3,
            command=lambda: webbrowser.open_new_tab('https://github.com/RikkaNotFound/RealESRGAN-GUI'))
        self.i18n.bind(self.view_source_code_btn, 'ViewSourceCode', attr='text')
        self.view_source_code_btn.grid(row=0, column=0, padx=(0, 5), pady=5)

        self.about_RealESRGAN_btn = ctk.CTkButton(
            self.btn_frame,
            text=self.i18n.t('AboutRealESRGAN'),
            fg_color='#0081f2',
            hover_color='#00529a',
            height=35,
            width=120,
            corner_radius=3,
            command=lambda: webbrowser.open_new_tab('https://github.com/xinntao/Real-ESRGAN'))
        self.i18n.bind(self.about_RealESRGAN_btn, 'AboutRealESRGAN', attr='text')
        self.about_RealESRGAN_btn.grid(row=0, column=1, padx=5, pady=5)

        self.download_models_btn = ctk.CTkButton(
            self.btn_frame,
            text=self.i18n.t('DownloadModels'),
            fg_color='#0081f2',
            hover_color='#00529a',
            height=35,
            width=120,
            corner_radius=3,
            command=lambda: webbrowser.open_new_tab('https://github.com/RikkaNotFound/RealESRGAN-GUI/releases/tag/models'))
        self.i18n.bind(self.download_models_btn, 'DownloadModels', attr='text')
        self.download_models_btn.grid(row=1, column=0, padx=(0, 5), pady=5)

        self.issue_feedback_btn = ctk.CTkButton(
            self.btn_frame,
            text=self.i18n.t('IssueFeedback'),
            fg_color='#0081f2',
            hover_color='#00529a',
            height=35,
            width=120,
            corner_radius=3,
            command=lambda: webbrowser.open_new_tab('https://github.com/RikkaNotFound/RealESRGAN-GUI/issues/new'))
        self.i18n.bind(self.issue_feedback_btn, 'IssueFeedback', attr='text')
        self.issue_feedback_btn.grid(row=1, column=1, padx=5, pady=5)

        self.footer_frame = ctk.CTkFrame(self.about_main_frame, fg_color='transparent')
        self.footer_frame.grid(row=7, column=0, pady=(0, 16))

        self.credits_label = ctk.CTkLabel(
            self.footer_frame,
            text=self.i18n.t('Credits'),
            font=('Microsoft YaHei', 12),
            text_color=('#6b7280', '#9ca3af'),
            justify='left')
        self.i18n.bind(self.credits_label, 'Credits', attr='text')
        self.credits_label.grid(row=6, column=0, pady=(16, 0), sticky='w')

        self.license_label = ctk.CTkLabel(
            self.footer_frame,
            text=self.i18n.t('LicenseInfo'),
            font=('Microsoft YaHei', 11),
            text_color=('#9ca3af', '#6b7280'),
            justify='left')
        self.i18n.bind(self.license_label, 'LicenseInfo', attr='text')
        self.license_label.grid(row=7, column=0, pady=(6, 0), sticky='w')

        self.tabview.select('Upscale')
        self.center_window()

    def set_appearance(self):
        appearance = self.appearance_var.get()
        # 切换立即生效
        ctk.set_appearance_mode(appearance)
        save_config(appearance=appearance)

    def set_format(self):
        fmt = self.format_var.get()
        self.output_format = fmt
        self.realESRGANtask.output_format = fmt

    def set_language(self, selected_language: str):
        lang = _LABEL_LANG.get(selected_language)
        if not lang or lang == self.i18n.lang:
            return

        no_upscaling = self.models[0]
        self.i18n.load(lang)

        new_no_upscaling = self.i18n.t('NoUpscaling')
        self.models[0] = new_no_upscaling
        self.models_option_menu.configure(values=self.models)

        if self.select_model_var.get() == no_upscaling:
            self.select_model_var.set(self.models[0])

        save_config(language=lang)

    def center_window(self):
        self.withdraw()
        self.geometry(f'{self.width}x{self.height}')
        self.update()

        user32 = ctypes.windll.user32
        hwnd = user32.GetParent(self.winfo_id()) or self.winfo_id()

        r = wintypes.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(r))
        # 窗口宽、高
        fw, fh = r.right - r.left, r.bottom - r.top
        # 屏幕宽、高
        sw, sh = user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
        self.geometry(f'+{(sw - fw) // 2}+{(sh - fh) // 2}')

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
            title=self.i18n.t('SelectFile'),
            filetypes=[
                (self.i18n.t('ImageFiles'), '*.jpg *.jpeg *.png *.bmp *.webp *.gif'),
                (self.i18n.t('JPEGImage'), '*.jpg *.jpeg'),
                (self.i18n.t('PNGImage'), '*.png'),
                (self.i18n.t('WEBPImage'), '*.webp'),
                (self.i18n.t('GIFImage'), '*.gif'),
                (self.i18n.t('AllFiles'), '*.*')
            ]
        )
        if self.input_path:
            self.file_entry.delete(0, 'end')
            self.file_entry.insert(0, self.input_path)
            self.realESRGANtask.input_path = self.input_path

    def select_output_path(self):
        self.output_path = filedialog.askdirectory(title=self.i18n.t('SelectSaveLocation'))
        self.save_entry.delete(0, 'end')
        self.save_entry.insert(0, self.output_path)
        self.realESRGANtask.output_path = self.output_path

    def get_models_list(self) -> list:
        models = os.listdir(MODELS_DIR)
        for i in range(len(models)):
            models[i] = models[i].split('.')[0]
        models = list(dict.fromkeys(models))
        return models

    def set_model(self, selected_model: str):
        code = self.model_from_display(selected_model)
        self.realESRGANtask.model = code
        self.model = code
        save_config(model=code)

    def model_to_display(self, code):
        if code == NO_UPSCALING:
            return self.i18n.t('NoUpscaling')
        else:
            return code

    def model_from_display(self, label):
        if label == self.i18n.t('NoUpscaling'):
            return NO_UPSCALING
        else:
            return label

    def start_task(self):
        if self.file_entry.get():

            if os.path.isdir(self.file_entry.get()):
                self.start_btn.configure(state='disabled')
                self.suspend_btn.grid(row=0, column=1, sticky='new')
                self.progress_bar.set(0)
                t = threading.Thread(
                    target=self.realESRGANtask.run
                )
                t.start()
                self.check_thread(t)
                self.after(100, self.poll_process)

            else:
                if self.file_entry.get().split('/')[-1].split('.')[-1].lower() not in ['jpg', 'jpeg', 'png', 'webp', 'gif']:
                    self.show_warning()
                    return
                self.start_btn.configure(state='disabled')
                self.suspend_btn.grid(row=0, column=1, sticky='new')
                self.progress_bar.set(0)
                t = threading.Thread(
                    target=self.realESRGANtask.run
                )
                t.start()
                self.check_thread(t)
                self.after(100,self.poll_process)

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
                self.logs_text.insert('end', 'done\n')
                self.logs_text.configure(state='disabled')
                self.logs_text.see('end')
                finished = True
                break

            if not process_log.strip().endswith('%'):
                self.logs_text.configure(state='normal')
                self.logs_text.insert('end', process_log)
                self.logs_text.configure(state='disabled')

        if self.logs_text.get('1.0', 'end').strip():
            self.logs_text.see('end')
        self.update_idletasks()

        if not finished:
            self.after(50, self.poll_process)

    def show_warning(self):
        messagebox.showwarning(title=self.i18n.t('WarningTitle'), message=self.i18n.t('WarningMessage'), master=self)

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

    # GPU列表
    def list_gpus(self, exe=EXE):
        _GPU_RE = re.compile(r'^\[(\d+)\s+(.+?)\]')
        models = self.get_models_list()
        dummy_in = os.path.join(tempfile.gettempdir(), '325325325325.png')
        dummy_out = os.path.join(tempfile.gettempdir(), '799799799799.png')
        r = subprocess.run(
            [exe, '-i', dummy_in, '-o', dummy_out, '-n', models[0]],
            capture_output=True,
            text=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        gpus = {}
        for line in (r.stdout + r.stderr).splitlines():
            m = _GPU_RE.match(line.strip())
            if m:
                gpus[int(m.group(1))] = m.group(2)
        return sorted(gpus.items())

    def _apply_gpus(self, gpus):
        self.gpus = gpus
        self.gpus_option_menu.configure(values=['Auto'] + [name for _, name in gpus])

    def refresh_gpus(self):
        def work():
            gpus = self.list_gpus()
            self.after(0, self._apply_gpus, gpus)
        threading.Thread(target=work, daemon=True).start()

    def set_gpu(self, gpu: str):
        if gpu == 'Auto':
            self.gpu = 'auto'
        else:
            self.gpu = 'auto'
            for i, name in self.gpus:
                if name == gpu:
                    self.gpu = str(i)
                    break

        self.realESRGANtask.gpu = self.gpu

    def set_tta(self):
        self.realESRGANtask.tta = self.tta_var.get()
        self.tta = self.tta_var.get()
        save_config(tta=self.tta)

    def set_open_output_folder(self):
        self.realESRGANtask.open_output_folder = self.open_output_folder_var.get()
        self.open_output_folder = self.open_output_folder_var.get()
        save_config(open_output_folder=self.open_output_folder)

    def set_tile_size(self, size: str):
        if size == 'Auto':
            self.tile_size = '0'
        else:
            self.tile_size = size
        self.realESRGANtask.tile_size = self.tile_size
        save_config(tile_size=self.tile_size)
