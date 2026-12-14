import customtkinter as ctk

class TabBar(ctk.CTkFrame):

    def __init__(self, master, height=40, font=("Microsoft YaHei", 14), **kwargs):
        super().__init__(master, **kwargs)

        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._bar = ctk.CTkFrame(self, height=height, fg_color='#f2f2f2')
        self._bar.grid(row=0, column=0, sticky='nsew')
        self._bar.pack_propagate(False)

        self._body = ctk.CTkFrame(self, fg_color='#ffffff')
        self._body.grid(row=1, column=0, sticky='nsew')
        self._body.grid_rowconfigure(0, weight=1)
        self._body.grid_columnconfigure(0, weight=1)

        self._font = font

        self._buttons = {}
        self._pages = {}

        self._current = None

    def add(self, name):
        btn = ctk.CTkButton(self._bar,
                            text=name,
                            text_color='black',
                            font=self._font,
                            height=30,
                            width=100,
                            corner_radius=0,
                            fg_color='#e2e2e2',
                            command=lambda n=name: self.select(n)
                            )
        btn.pack(side='left', fill='y', padx=(3,0), pady=(6, 0))
        self._buttons[name] = btn

        page = ctk.CTkFrame(self._body, fg_color="transparent")
        page.grid(row=0, column=0, sticky="nsew")
        self._pages[name] = page
        return page

    def select(self, name):
        if name == self._current:
            return
        self._current = name
        for n, p in self._pages.items():
            if n == name:
                p.grid()
            else:
                p.grid_remove()

        for n, b in self._buttons.items():
            if n == name:
                b.configure(fg_color='#ffffff')
            else:
                b.configure(fg_color='#e2e2e2')

    @property
    def buttons(self):
        return self._buttons
