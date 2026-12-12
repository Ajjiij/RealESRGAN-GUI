import json
import os

LOCALE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "locales")


class I18N:
    def __init__(self, lang="zh_CN"):
        self.lang = lang
        self._data = {}
        self._bindings = []
        self.load(lang)

    def load(self, lang):
        self.lang = lang
        path = os.path.join(LOCALE_DIR, f"{lang}.json")
        with open(path, encoding="utf-8") as f:
            self._data = json.load(f)
        self.apply_all()

    def t(self, key):
        return self._data.get(key, key)

    def bind(self, component, key, attr="text"):
        self._bindings.append((component, key, attr))
        self._apply_one(component, key, attr)
        return component

    def _apply_one(self, component, key, attr):
        if not component.winfo_exists():
            return
        text = self.t(key)
        if attr == "text":
            component.configure(text=text)
        elif attr == "placeholder_text":
            component.configure(placeholder_text=text)

    def apply_all(self):
        new_bindings = []
        for c, k, a in self._bindings:
            if c.winfo_exists():
                new_bindings.append((c, k, a))
        self._bindings = new_bindings

        for c, k, a in self._bindings:
            self._apply_one(c, k, a)