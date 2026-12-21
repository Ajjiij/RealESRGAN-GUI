import os
import re
import subprocess
from queue import Queue
from typing import Tuple
from PIL import Image, ImageSequence
import psutil

_SCALE_PATTERNS = (
    re.compile(r'-x(\d+)', re.I),
    re.compile(r'_x(\d+)', re.I),
    re.compile(r'^(\d+)x', re.I),
    re.compile(r'x(\d+)', re.I),
)

class RealESRGANTask:

    def __init__(
            self,
            input_path: str,
            output_path: str,
            model: str,
            scale: str,
            progress_bar_queue: Queue[Tuple[str,float]],
            output_format: str,
            gpu: str,
            tta: bool,
            open_output_folder: bool,
            tile_size: str):
        self._input_path = input_path
        self._output_path = output_path
        self._model = model
        self._scale = scale
        self._progress_bar_queue = progress_bar_queue
        self._proc = None
        self._output_format = output_format
        self._gpu = gpu
        self._tta = tta
        self._open_output_folder = open_output_folder
        self._tile_size = tile_size

    def _output_ext(self) -> str:
        input_ext = os.path.splitext(self._input_path)[1].lstrip('.').lower()
        fmt = self._output_format

        if fmt == 'auto':
            ext = input_ext
        else:
            ext = fmt

        return ext

    def _model_scale(self, model: str):
        for pat in _SCALE_PATTERNS:
            m = pat.search(model)
            if m:
                return m.group(1)
        return None

    def _is_animated(self) -> bool:
        with Image.open(self._input_path) as img:
            return getattr(img, 'is_animated', False) and img.n_frames > 1

    def run(self):
        ext = self._output_ext()
        # 批量操作
        if os.path.isdir(self._input_path):
            return self.run_batch(self._output_format)
        # 输出格式选为gif、webp并且输入图片是动画图片时执行_run_animation
        if ext in ('gif', 'webp') and self._is_animated():
            return self._run_animation(ext)
        # 非动画图片执行_run_single
        return self._run_single(ext)

    def _run_single(self, ext: str):

        new_filename = self._model + '-' + self._scale + 'x' + os.path.splitext(os.path.basename(self._input_path))[0] + '.' + ext
        scale = self._scale or self._model_scale(self._model) or ''

        if not self._output_path or self._output_path == '':
            full_output_path = os.path.join(os.path.dirname(self._input_path), new_filename)
        else:
            full_output_path = os.path.join(self._output_path, new_filename)
        full_output_path = os.path.normpath(full_output_path)

        if ext == 'gif':
            if self._model == 'no_upscaling':
                with Image.open(self._input_path) as img:
                    img.save(full_output_path, save_all=False)
                    self._progress_bar_queue.put(('100.00%', 1.0))

            else:
                tmp = full_output_path[:-4] + '.tmp.png'
                command_list = ['realesrgan-ncnn-vulkan.exe',
                                '-i', self._input_path,
                                '-o', tmp,
                                '-n', self._model,
                                '-s', scale,
                                '-g', self._gpu,
                                '-t', self._tile_size]
                if self._tta:
                    command_list.append('-x')

                proc = subprocess.Popen(
                    command_list,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True
                )
                self._proc = psutil.Process(proc.pid)

                pat = re.compile(r'(\d+\.\d+)%')
                for line in iter(proc.stdout.readline, ''):
                    m = pat.search(line)
                    if m:
                        process_num = float(m.group(1))
                        self._progress_bar_queue.put((line, process_num / 100))
                    else:
                        self._progress_bar_queue.put((line, -1.0))
                proc.wait()
                Image.open(tmp).save(full_output_path, save_all=False)
                os.remove(tmp)
                self._progress_bar_queue.put(('100.00%', 1.0))
            if self._open_output_folder:
                subprocess.Popen(['explorer.exe', f'/select,{full_output_path}'])

        else:
            if self._model == 'no_upscaling':
                with Image.open(self._input_path) as img:
                    if ext in ('jpg', 'jpeg') and img.mode not in ('RGB', 'L'):
                        img = img.convert('RGB')
                    img.save(full_output_path, quality=95)
                    self._progress_bar_queue.put(('100.00%', 1.0))
            else:
                command_list = ['realesrgan-ncnn-vulkan.exe',
                                '-i', self._input_path,
                                '-o', full_output_path,
                                '-n', self._model,
                                '-s', scale,
                                '-g', self._gpu,
                                '-t', self._tile_size]
                if self._tta:
                    command_list.append('-x')

                proc = subprocess.Popen(
                    command_list,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True
                )
                self._proc = psutil.Process(proc.pid)

                pat = re.compile(r'(\d+\.\d+)%')
                for line in iter(proc.stdout.readline, ''):
                    m = pat.search(line)
                    if m:
                        process_num = float(m.group(1))
                        self._progress_bar_queue.put((line, process_num / 100))
                    else:
                        self._progress_bar_queue.put((line, -1.0))
                proc.wait()

                if ext in ('jpg', 'jpeg') and os.path.exists(full_output_path + '.png'):
                    with Image.open(full_output_path + '.png') as img:
                        if img.mode not in ('RGB', 'L'):
                            img = img.convert('RGB')
                        img.save(full_output_path, quality=95)
                    os.remove(full_output_path + '.png')

                self._progress_bar_queue.put(('100.00%', 1.0))
            if self._open_output_folder:
                subprocess.Popen(['explorer.exe', f'/select,{full_output_path}'])

    # 输出格式选为gif、webp并且输入图片是动画图片时执行
    def _run_animation(self, ext: str):

        new_filename = self._model + '-' + self._scale + 'x' + os.path.splitext(os.path.basename(self._input_path))[0] + '.' + ext
        scale = self._scale or self._model_scale(self._model) or ''

        if not self._output_path or self._output_path == '':
            full_output_path = os.path.join(os.path.dirname(self._input_path),new_filename)
        else:
            full_output_path = os.path.join(self._output_path,new_filename)
        full_output_path = os.path.normpath(full_output_path)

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
            durations.append(frame.info.get('duration') or 100)
            total += 1
        loop = src.info.get('loop', 0)
        if self._model == 'no_upscaling':
            folder = tmp_folder
        else:
            command_list = ['realesrgan-ncnn-vulkan.exe',
                            '-i', os.path.abspath(tmp_folder),
                            '-o', os.path.abspath(tmp_plus_folder),
                            '-n', self._model,
                            '-s', scale,
                            '-j', '1:1:1',
                            '-g', self._gpu,
                            '-t', self._tile_size]
            if self._tta:
                command_list.append('-x')

            proc = subprocess.Popen(
                command_list,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True
            )
            self._proc = psutil.Process(proc.pid)
            pat = re.compile(r'(\d+\.\d+)%')
            done = 0
            for line in iter(proc.stdout.readline, ''):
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
            folder = tmp_plus_folder

        files = sorted(os.listdir(folder))

        tmp_files = []
        for f in files:
            if f.lower().endswith('.png'):
                tmp_files.append(f)
        files = tmp_files

        for f in files:
            with Image.open(os.path.join(folder, f)) as img:
                frames.append(img.convert('RGBA').copy())

        if ext == 'gif':
            rgb = []
            for f in frames:
                new_img = f.convert('RGB')
                rgb.append(new_img)
            rgb[0].save(full_output_path,
                        save_all=True,
                        append_images=rgb[1:],
                        duration=durations,
                        loop=loop,
                        disposal=2,
                        optimize=False)

        else:
            frames[0].save(full_output_path,
                           save_all=True,
                           append_images=frames[1:],
                           duration=durations,
                           loop=loop,
                           quality=90,
                           method=4)
        self._progress_bar_queue.put(('100.00%', 1.0))

        for name in os.listdir(tmp_folder):
            path = os.path.join(tmp_folder, name)
            if os.path.isfile(path):
                os.remove(path)

        for name in os.listdir(tmp_plus_folder):
            path = os.path.join(tmp_plus_folder, name)
            if os.path.isfile(path):
                os.remove(path)

        if self._open_output_folder:
            subprocess.Popen(['explorer.exe', f'/select,{full_output_path}'])

    def run_batch(self, ext: str):
        new_dirname = self._model + '-' + self._scale + 'x' + os.path.basename(self._input_path)
        scale = self._scale or self._model_scale(self._model) or ''

        if not self._output_path or self._output_path == '':
            full_output_path = os.path.join(os.path.dirname(self._input_path),new_dirname)
        else:
            full_output_path = os.path.join(self._output_path,new_dirname)
        full_output_path = os.path.normpath(full_output_path)

        # 不放大时
        if self._model == 'no_upscaling':
            os.makedirs(full_output_path, exist_ok=True)

            for name in os.listdir(self._input_path):
                src = os.path.join(self._input_path, name)

                if not os.path.isfile(src):
                    continue
                if os.path.splitext(name)[1].lower() not in ('.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp'):
                    continue

                file_ext = ext
                if file_ext == 'auto':
                    file_ext = os.path.splitext(name)[1].lstrip('.').lower()

                dst = os.path.join(full_output_path, os.path.splitext(name)[0] + '.' + file_ext)

                try:
                    with Image.open(src) as img:

                        # 为动态图片时
                        if getattr(img, 'is_animated', False) and img.n_frames > 1:
                            if file_ext in ('jpg', 'jpeg') and img.mode not in ('RGB', 'L'):
                                img.seek(0)
                                img = img.convert('RGB')
                                img.save(dst, quality=95)
                            if file_ext == 'png':
                                img.seek(0)
                                img.save(dst)
                            elif file_ext in ('gif', 'webp'):
                                frames, durations = [], []
                                for i in range(img.n_frames):
                                    img.seek(i)
                                    frames.append(img.copy())
                                    durations.append(img.info.get('duration') or 100)
                                frames[0].save(
                                    dst,
                                    save_all=True,
                                    append_images=frames[1:],
                                    duration=durations,
                                    disposal=2,
                                    loop=0,
                                    quality=90
                                )
                        # 为静图时
                        else:
                            if file_ext in ('jpg', 'jpeg') and img.mode not in ('RGB', 'L'):
                                img = img.convert('RGB')
                            img.save(dst, quality=95)

                except Exception as e:
                    self._progress_bar_queue.put((f'skip {name}: {e}\n', -1.0))

            self._progress_bar_queue.put(('100.00%', 1.0))

            if self._open_output_folder:
                subprocess.Popen(['explorer.exe', f'/select,{full_output_path}'])

        # 放大时
        else:
            os.makedirs(full_output_path, exist_ok=True)
            # 输出格式为gif时
            if ext == 'gif':
                for name in os.listdir(self._input_path):
                    src = os.path.join(self._input_path, name)
                    if not os.path.isfile(src):
                        continue
                    if os.path.splitext(name)[1].lower() not in ('.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp'):
                        continue

                    dst = os.path.join(full_output_path, os.path.splitext(name)[0] + '.' + ext)

                    try:
                        with Image.open(src) as img:

                            # 为动态图片时
                            if getattr(img, 'is_animated', False) and img.n_frames > 1:
                                tmp_folder = 'gif_frames'
                                tmp_plus_folder = 'gif_frames_plus'
                                os.makedirs(tmp_folder, exist_ok=True)
                                os.makedirs(tmp_plus_folder, exist_ok=True)
                                if ext in ('gif', 'webp'):
                                    frames, durations = [], []
                                    total = 0

                                    for idx, frame in enumerate(ImageSequence.Iterator(img)):
                                        im = frame.convert('RGBA').copy()
                                        im.save(os.path.join(tmp_folder, f'frame_{idx:03d}.png'))
                                        durations.append(frame.info.get('duration') or 100)
                                        total += 1
                                    loop = img.info.get('loop', 0)
                                    command_list = ['realesrgan-ncnn-vulkan.exe',
                                                    '-i', os.path.abspath(tmp_folder),
                                                    '-o', os.path.abspath(tmp_plus_folder),
                                                    '-n', self._model,
                                                    '-s', scale,
                                                    '-j', '1:1:1',
                                                    '-g', self._gpu,
                                                    '-t', self._tile_size]
                                    if self._tta:
                                        command_list.append('-x')

                                    proc = subprocess.Popen(
                                        command_list,
                                        stdout=subprocess.PIPE,
                                        stderr=subprocess.STDOUT,
                                        text=True
                                    )
                                    self._proc = psutil.Process(proc.pid)
                                    pat = re.compile(r'(\d+\.\d+)%')
                                    done = 0
                                    for line in iter(proc.stdout.readline, ''):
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
                                    folder = tmp_plus_folder

                                files = sorted(os.listdir(folder))

                                tmp_files = []
                                for f in files:
                                    if f.lower().endswith('.png'):
                                        tmp_files.append(f)
                                files = tmp_files

                                for f in files:
                                    with Image.open(os.path.join(folder, f)) as im:
                                        frames.append(im.convert('RGBA').copy())

                                rgb = []
                                for f in frames:
                                    new_img = f.convert('RGB')
                                    rgb.append(new_img)
                                rgb[0].save(dst,
                                            save_all=True,
                                            append_images=rgb[1:],
                                            duration=durations,
                                            loop=loop,
                                            disposal=2,
                                            optimize=False)

                                for tmp_name in os.listdir(tmp_folder):
                                    path = os.path.join(tmp_folder, tmp_name)
                                    if os.path.isfile(path):
                                        os.remove(path)
                                for tmp_name in os.listdir(tmp_plus_folder):
                                    path = os.path.join(tmp_plus_folder, tmp_name)
                                    if os.path.isfile(path):
                                        os.remove(path)

                            # 为静图时
                            else:
                                tmp = os.path.splitext(dst)[0] + '.tmp.png'
                                command_list = ['realesrgan-ncnn-vulkan.exe',
                                                '-i', src,
                                                '-o', tmp,
                                                '-n', self._model,
                                                '-s', scale,
                                                '-g', self._gpu,
                                                '-t', self._tile_size]
                                if self._tta:
                                    command_list.append('-x')

                                proc = subprocess.Popen(
                                    command_list,
                                    stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT,
                                    text=True
                                )
                                self._proc = psutil.Process(proc.pid)

                                pat = re.compile(r'(\d+\.\d+)%')
                                for line in iter(proc.stdout.readline, ''):
                                    m = pat.search(line)
                                    if m:
                                        process_num = float(m.group(1))
                                        self._progress_bar_queue.put((line, process_num / 100))
                                    else:
                                        self._progress_bar_queue.put((line, -1.0))
                                proc.wait()
                                Image.open(tmp).save(dst, save_all=False)
                                os.remove(tmp)


                    except Exception as e:
                        self._progress_bar_queue.put((f'skip {name}: {e}\n', -1.0))
                self._progress_bar_queue.put(('100.00%', 1.0))
                if self._open_output_folder:
                    subprocess.Popen(['explorer.exe', f'/select,{full_output_path}'])

            # 输出格式非gif时
            else:
                command_list = ['realesrgan-ncnn-vulkan.exe',
                                '-i', self._input_path,
                                '-o', full_output_path,
                                '-n', self._model,
                                '-s', scale,
                                '-j', '1:1:1',
                                '-g', self._gpu,
                                '-t', self._tile_size]

                if ext != 'auto' and ext != 'gif':
                    command_list += ['-f', ext]

                if self._tta:
                    command_list.append('-x')

                os.makedirs(full_output_path, exist_ok=True)

                proc = subprocess.Popen(
                    command_list,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True
                )

                self._proc = psutil.Process(proc.pid)

                pat = re.compile(r'(\d+\.\d+)%')
                for line in iter(proc.stdout.readline, ''):
                    m = pat.search(line)
                    if m:
                        process_num = float(m.group(1))
                        self._progress_bar_queue.put((line, process_num / 100))
                    else:
                        self._progress_bar_queue.put((line, -1.0))
                proc.wait()

                if ext == 'jpg':
                    for f in os.listdir(full_output_path):
                        if f.lower().endswith('.jpg.png'):
                            p = os.path.join(full_output_path, f)
                            with Image.open(p) as img:
                                if img.mode not in ('RGB', 'L'):
                                    img = img.convert('RGB')
                                img.save(p[:-4], quality=95)
                            os.remove(p)

                self._progress_bar_queue.put(('100.00%', 1.0))
                if self._open_output_folder:
                    subprocess.Popen(['explorer.exe', f'/select,{full_output_path}'])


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

    @property
    def output_format(self):
        return self._output_format

    @output_format.setter
    def output_format(self, new_output_format):
        self._output_format = new_output_format

    @property
    def gpu(self):
        return self._gpu

    @gpu.setter
    def gpu(self, value):
        self._gpu = value

    @property
    def tta(self):
        return self._tta

    @tta.setter
    def tta(self, value):
        self._tta = value

    @property
    def open_output_folder(self):
        return self._open_output_folder

    @open_output_folder.setter
    def open_output_folder(self, value):
        self._open_output_folder = value

    @property
    def tile_size(self):
        return self._tile_size

    @tile_size.setter
    def tile_size(self, value):
        self._tile_size = value