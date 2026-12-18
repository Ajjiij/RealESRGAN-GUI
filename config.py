import json
import os

CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config.json')

DEFAULTS = {'language': 'zh_CN',
            'model': 'realesr-animevideov3-x2',
            'appearance': 'System',
            'tta': False,
            'open_output_folder': False,
            'tile_size': '0'}

def load_config():
    try:
        with open(CONFIG_PATH, encoding='utf-8') as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return dict(DEFAULTS)

    config = dict(DEFAULTS)
    config.update(data)
    return config


def save_config(**kw):
    config = load_config()
    config.update(kw)
    with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)