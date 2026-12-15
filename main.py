from app import RealESRGANApp
import customtkinter as ctk
from config import load_config

if __name__ == '__main__':
    ctk.set_appearance_mode(load_config().get('appearance', 'System'))
    ctk.set_default_color_theme('blue')

    app = RealESRGANApp()
    app.mainloop()