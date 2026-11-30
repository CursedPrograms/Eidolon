"""Eidolon's engine: one picture in, a 3D model out, with TripoSR (Stability AI and Tripo AI, MIT).

The background comes off with U2-Net-p (the small salient-object model Chimera's Select Subject uses), the object is
framed the way TripoSR was trained (centred, filling a set share of the square, on grey), TripoSR turns it into a
triplane, and marching cubes takes the surface out of it, coloured from the triplane at every vertex.
"""
import io
import os
import threading
import time
import urllib.request

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
U2NETP_URL = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2netp.onnx"


def model_dir():
    """TripoSR's folder: EIDOLON_MODEL_DIR, else F:\\AIModels\\triposr (this PC's model store), else models\\triposr
    beside Eidolon (downloaded there from Hugging Face the first time, about 1.7 GB)."""
    if os.environ.get("EIDOLON_MODEL_DIR"):
        return os.environ["EIDOLON_MODEL_DIR"]
    if os.path.isdir(r"F:\AIModels"):
        return r"F:\AIModels\triposr"
    return os.path.join(HERE, "models", "triposr")


def u2netp_path():
    if os.path.isdir(r"F:\AIModels"):
        return r"F:\AIModels\segment\u2netp.onnx"
    return os.path.join(HERE, "models", "u2netp.onnx")


class Engine:
    def __init__(self, say=print):
        self.say = say
        self.model = None
        self.device = "cpu"
        self.gpu = "the processor"
        self.lock = threading.Lock()
        self.seg = None

    # ---- loading -------------------------------------------------------------------------------------------
    def load(self):
        if self.model is not None:
            return
        import torch
        from tsr.system import TSR
        d = model_dir()
        if not os.path.exists(os.path.join(d, "model.ckpt")):
            self.say(f"Downloading TripoSR (about 1.7 GB, once) to {d}")
            os.makedirs(d, exist_ok=True)
            os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
            from huggingface_hub import hf_hub_download
            for f in ("config.yaml", "model.ckpt"):
                hf_hub_download("stabilityai/TripoSR", f, local_dir=d)
        self.say("Loading TripoSR")
        model = TSR.from_pretrained(d, config_name="config.yaml", weight_name="model.ckpt")
        if torch.cuda.is_available():
            self.device = "cuda:0"
            self.gpu = torch.cuda.get_device_name(0)
        model.renderer.set_chunk_size(8192)   # keeps a 4-6 GB card happy
        self.model = model.to(self.device)
        self.say(f"Ready, on {self.gpu}")

    # ---- the picture -----------------------------------------------------------------------------------------
    def _segment(self, rgb):
        """The main subject's 0..1 mask (U2-Net-p, as rembg runs it: 320 x 320, scaled to its brightest, ImageNet)."""
        import onnxruntime as ort
        if self.seg is None:
            p = u2netp_path()
            if not os.path.exists(p):
                os.makedirs(os.path.dirname(p), exist_ok=True)
                self.say("Downloading the background remover (5 MB, once)")
                urllib.request.urlretrieve(U2NETP_URL, p)
            self.seg = ort.InferenceSession(p, providers=["CPUExecutionProvider"])
        small = np.asarray(rgb.resize((320, 320), Image.LANCZOS), dtype=np.float32)
        small = small / max(small.max(), 1e-6)
        mean, std = np.array([0.485, 0.456, 0.406], np.float32), np.array([0.229, 0.224, 0.225], np.float32)
        x = ((small - mean) / std).transpose(2, 0, 1)[None]
        out = self.seg.run(None, {self.seg.get_inputs()[0].name: x})[0][0, 0]
        out = (out - out.min()) / max(out.max() - out.min(), 1e-6)
        return np.asarray(Image.fromarray((out * 255).astype(np.uint8)).resize(rgb.size, Image.LANCZOS), np.float32) / 255

    def prepare(self, img, remove_bg=True, foreground=0.85):
        """The picture as TripoSR wants it: the object cut out, centred, filling `foreground` of a square, on grey.
        Returns (the 512 x 512 RGB for the model, the cut-out RGBA to show)."""
        from tsr.utils import resize_foreground
        img = img.convert("RGBA")
        alpha = np.asarray(img)[:, :, 3]
        if remove_bg and alpha.min() > 250:   # a picture with its own transparency keeps it
            mask = self._segment(img.convert("RGB"))
            rgba = np.asarray(img).copy()
            rgba[:, :, 3] = (np.clip((mask - 0.1) / 0.8, 0, 1) * 255).astype(np.uint8)
            img = Image.fromarray(rgba)
        if np.asarray(img)[:, :, 3].max() < 10:
            raise ValueError("Nothing was found in the picture to make a model of")
        framed = resize_foreground(img, float(np.clip(foreground, 0.5, 1.0)))
        a = np.asarray(framed, dtype=np.float32) / 255
        rgb = a[:, :, :3] * a[:, :, 3:4] + (1 - a[:, :, 3:4]) * 0.5
        model_in = Image.fromarray((rgb * 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS)
        return model_in, framed

    # ---- the model -------------------------------------------------------------------------------------------
    def make(self, img, remove_bg=True, foreground=0.85, resolution=256, threshold=25.0, smooth=0, colours=True, largest=True):
        """A trimesh of the object in the picture, upright (y up, facing the viewer), and the cut-out shown."""
        import torch
        import trimesh
        from tsr.utils import to_gradio_3d_orientation
        with self.lock:
            self.load()
            t0 = time.time()
            model_in, cutout = self.prepare(img, remove_bg, foreground)
            self.say("Building the shape")
            with torch.no_grad():
                codes = self.model([model_in], device=self.device)
            self.say("Taking the surface out")
            mesh = self.model.extract_mesh(codes, colours, resolution=int(resolution), threshold=float(threshold))[0]
            if len(mesh.faces) == 0:
                raise ValueError("No surface came out: lower the threshold")
            # PyMCubes winds its triangles the other way round from torchmcubes: faces must point outwards
            if mesh.volume < 0:
                mesh.invert()
            if largest:   # stray bits (a shadow, a speck the cut-out kept) dropped: the biggest piece stays
                parts = mesh.split(only_watertight=False)
                if len(parts) > 1:
                    mesh = max(parts, key=lambda p: p.area)
            if smooth > 0:
                trimesh.smoothing.filter_taubin(mesh, iterations=int(smooth) * 4)
            mesh = to_gradio_3d_orientation(mesh)
            # and turned round to face +Z, glTF's front (Blender, game engines and the viewer look at it from there)
            mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [0, 1, 0]))
            if self.device.startswith("cuda"):
                torch.cuda.empty_cache()
            stats = {"vertices": int(len(mesh.vertices)), "faces": int(len(mesh.faces)), "seconds": round(time.time() - t0, 1),
                     "device": self.gpu}
            return mesh, cutout, stats


def export(mesh, fmt="glb", height_cm=0.0):
    """The mesh as a file's bytes: glb, obj, stl or ply; scaled so it stands height_cm tall (0: as made, about 1
    unit) and resting on the ground."""
    import trimesh
    m = mesh.copy()
    lo, hi = m.bounds
    m.apply_translation([-(lo[0] + hi[0]) / 2, -lo[1], -(lo[2] + hi[2]) / 2])
    if height_cm and height_cm > 0:
        h = hi[1] - lo[1]
        if h > 0:
            m.apply_scale(height_cm / 100.0 / h)   # metres: glTF's unit
    if fmt == "stl":
        return trimesh.exchange.stl.export_stl(m)
    if fmt == "obj":
        return trimesh.exchange.obj.export_obj(m, include_color=True).encode("utf-8")
    if fmt == "ply":
        return trimesh.exchange.ply.export_ply(m)
    return trimesh.exchange.gltf.export_glb(trimesh.Scene(m))
