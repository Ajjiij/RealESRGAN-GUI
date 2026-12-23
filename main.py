import ctypes
import sys

from app import RealESRGANApp
import customtkinter as ctk
from config import load_config

if __name__ == '__main__':
    if sys.platform == 'win32':
        # 在创建窗口前设置任务栏分组，避免与其他 Python 程序共用图标。
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('RikkaNotFound.RealESRGAN.GUI')

    ctk.set_appearance_mode(load_config().get('appearance', 'System'))
    ctk.set_default_color_theme('blue')

    app = RealESRGANApp()
    app.mainloop()
