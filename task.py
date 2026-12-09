import os
import re
import subprocess
from queue import Queue
from typing import Tuple
from PIL import Image, ImageSequence
import psutil

class RealESRGANTask:

    def __init__(self, input_path: str, output_path: str, model: str, scale: str, progress_bar_queue: Queue[Tuple[str,float]]):
        self._input_path = input_path
        self._output_path = output_path
        self._model = model
        self._scale = scale
        self._progress_bar_queue = progress_bar_queue
        self._proc = None

    def run_single(self):

        new_filename = self._model + '-' + self._scale + 'x' + os.path.basename(self._input_path)
        m = re.search(r"-x(\d)", self._model)
        scale = m.group(1)

        if not self._output_path or self._output_path == '':
            full_output_path = os.path.join(os.path.dirname(self._input_path),new_filename)
        else:
            full_output_path = os.path.join(self._output_path,new_filename)

        # 统一斜杠格式
        # full_output_path = os.path.normpath(full_output_path)

        command_list = ['realesrgan-ncnn-vulkan.exe',
                        '-i',
                        self._input_path,
                        '-o',
                        full_output_path,
                        '-n',
                        self._model,
                        '-s',
                        scale]

        proc = subprocess.Popen(
            command_list,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True
        )
        self._proc = psutil.Process(proc.pid)

        pat = re.compile(r"(\d+\.\d+)%")
        for line in iter(proc.stdout.readline, ""):
            m = pat.search(line)
            if m:
                process_num = float(m.group(1))
                self._progress_bar_queue.put((line, process_num / 100))
            else:
                self._progress_bar_queue.put((line, -1.0))
        proc.wait()
        self._progress_bar_queue.put(('100.00%',1.0))

    # 格式为gif时执行
    def run_gif(self):
        new_filename = self._model + '-' + self._scale + 'x' + os.path.basename(self._input_path)
        m = re.search(r"-x(\d)", self._model)
        scale = m.group(1)

        if not self._output_path or self._output_path == '':
            full_output_path = os.path.join(os.path.dirname(self._input_path),new_filename)
        else:
            full_output_path = os.path.join(self._output_path,new_filename)

        src = Image.open(self._input_path)
        frames, durations = [], []

        tmp_folder = 'gif_frames'
        tmp_plus_folder = 'gif_frames_plus'
        os.makedirs(tmp_folder, exist_ok=True)
        os.makedirs(tmp_plus_folder, exist_ok=True)

        total = 0

        for idx, frame in enumerate(ImageSequence.Iterator(src)):
            img = frame.convert('RGBA').copy()
            img.save(os.path.join(tmp_folder,f'frame_{idx:03d}.png'))
            durations.append(frame.info.get('duration', 100))
            total += 1
        loop = src.info.get('loop', 0)

        command_list = ['realesrgan-ncnn-vulkan.exe',
                        '-i',
                        os.path.abspath(tmp_folder),
                        '-o',
                        os.path.abspath(tmp_plus_folder),
                        '-n',
                        self._model,
                        '-s',
                        scale,
                        '-j',
                        '1:1:1']

        proc = subprocess.Popen(
            command_list,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True
        )
        self._proc = psutil.Process(proc.pid)
        pat = re.compile(r"(\d+\.\d+)%")
        done = 0
        for line in iter(proc.stdout.readline, ""):
            m = pat.search(line)
            if m:
                process_num = float(m.group(1))
                if process_num == 0.0:
                    done += 1
                process_num = (done - 1 + process_num / 100) / total
                self._progress_bar_queue.put((line, process_num))
            else:
                self._progress_bar_queue.put((line, -1.0))
        proc.wait()
        self._progress_bar_queue.put(('100.00%', 1.0))

        files = sorted(os.listdir(tmp_plus_folder))

        tmp_files = []
        for f in files:
            if f.lower().endswith('.png'):
                tmp_files.append(f)
        files = tmp_files

        for f in files:
            with Image.open(os.path.join(tmp_plus_folder, f)) as img:
                frames.append(img.convert("RGBA").copy())

        frames[0].save(
            full_output_path,
            save_all=True,
            append_images=frames[1:],
            duration=durations,
            loop=loop,
            disposal=2,
            optimize=False,
        )

        for name in os.listdir(tmp_folder):
            path = os.path.join(tmp_folder, name)
            if os.path.isfile(path):
                os.remove(path)

        for name in os.listdir(tmp_plus_folder):
            path = os.path.join(tmp_plus_folder, name)
            if os.path.isfile(path):
                os.remove(path)

    def run_batch(self):
        new_dirname = self._model + '-' + self._scale + 'x' + os.path.basename(self._input_path)
        m = re.search(r"-x(\d)", self._model)
        scale = m.group(1)

        if not self._output_path or self._output_path == '':
            full_output_path = os.path.join(os.path.dirname(self._input_path),new_dirname)
        else:
            full_output_path = os.path.join(self._output_path,new_dirname)

        command_list = ['realesrgan-ncnn-vulkan.exe',
                        '-i',
                        self._input_path,
                        '-o',
                        full_output_path,
                        '-n',
                        self._model,
                        '-s',
                        scale,
                        '-j',
                        '1:1:1']

        os.makedirs(full_output_path, exist_ok=True)

        proc = subprocess.Popen(
            command_list,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True
        )

        self._proc = psutil.Process(proc.pid)

        pat = re.compile(r"(\d+\.\d+)%")
        for line in iter(proc.stdout.readline, ""):
            m = pat.search(line)
            if m:
                process_num = float(m.group(1))
                self._progress_bar_queue.put((line, process_num / 100))
            else:
                self._progress_bar_queue.put((line, -1.0))
        proc.wait()
        self._progress_bar_queue.put(('100.00%', 1.0))


    @property
    def input_path(self):
        return self._input_path

    @input_path.setter
    def input_path(self, new_input_path: str):
        self._input_path = new_input_path

    @property
    def output_path(self):
        return self._output_path

    @output_path.setter
    def output_path(self, new_output_path: str):
        self._output_path = new_output_path

    @property
    def model(self):
        return self._model

    @model.setter
    def model(self, new_model: str):
        self._model = new_model

    @property
    def scale(self):
        return self._scale

    @scale.setter
    def scale(self, new_scale: str):
        self._scale = new_scale

    @property
    def proc(self):
        return self._proc
