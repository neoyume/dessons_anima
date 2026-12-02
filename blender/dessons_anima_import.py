# dessons_anima → Blender
# Importe un projet dessons_anima (.json) en objet Grease Pencil animé.
# Licence : PolyForm Noncommercial 1.0.0, comme dessons_anima.

bl_info = {
    "name": "dessons_anima import",
    "author": "neoyume",
    "version": (1, 0, 0),
    "blender": (4, 3, 0),
    "location": "Fichier > Importer > dessons_anima (.json)",
    "description": "Importe les traits d'un projet dessons_anima en Grease Pencil animé",
    "category": "Import-Export",
}

import json
import math
import os
import re

import bpy
from bpy.props import BoolProperty, FloatProperty, StringProperty
from bpy_extras.io_utils import ImportHelper

EPS = 1e-4
VIDEO_EXT = (".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi")


# ---------- lecture du projet ----------

class Stroke:
    __slots__ = ("c", "size", "op", "neon", "hold", "fade", "prog", "pr", "tail", "x", "y", "p", "t", "t0", "t1")


def load_project(path):
    with open(path, encoding="utf-8") as f:
        o = json.load(f)
    if not isinstance(o, dict) or o.get("app") != "traitlive" or not isinstance(o.get("strokes"), list):
        raise ValueError("Ce fichier n'est pas un projet dessons_anima")
    strokes = []
    for d in o["strokes"]:
        pts = d.get("p") or []
        if len(pts) < 4:
            continue
        s = Stroke()
        s.c = d.get("c", "#000000")
        s.size = float(d.get("z", 8))
        s.op = float(d.get("o", 1))
        s.neon = d.get("b") == "neon"
        h = d.get("h", "end")
        s.hold = math.inf if h == "end" else int(h)  # -1 : visible sur toute la vidéo
        s.fade, s.prog, s.pr, s.tail = bool(d.get("f")), bool(d.get("g")), bool(d.get("r")), bool(d.get("q"))
        s.x, s.y, s.p, s.t = pts[0::4], pts[1::4], pts[2::4], pts[3::4]
        n = min(len(s.x), len(s.y), len(s.p), len(s.t))
        s.x, s.y, s.p, s.t = s.x[:n], s.y[:n], s.p[:n], s.t[:n]
        s.t0, s.t1 = min(s.t), max(s.t)
        strokes.append(s)
    return o, strokes


# ---------- visibilité image par image (même logique que visInfo dans index.html) ----------

def frame_of(t, fps):
    return math.floor(t * fps + EPS)


def vis_info(s, T, fps):
    """None si le trait est invisible, sinon (alpha, lim, lo, taper)."""
    if s.hold == -1:
        return (1.0, math.inf, -math.inf, None)
    f, fs, fe = frame_of(T, fps), frame_of(s.t0, fps), frame_of(s.t1, fps)
    if f < fs:
        return None
    a = 1.0
    if s.hold != math.inf:
        if f > fe + s.hold - 1:
            return None
        if s.tail:  # chaque point vit `hold` images à partir du moment où il a été tracé
            lo = (f - s.hold + 1 - EPS) / fps
            return (1.0, T, lo, (lo, T) if s.fade else None)
        if s.fade and f > fe:
            a = 1 - (f - fe) / s.hold
    lim = T if (s.prog and f <= fe and s.t1 > s.t0) else math.inf
    return (a, lim, -math.inf, None)


def visible_range(s, v):
    a, lim, lo, tp = v
    n = len(s.t)
    if lim != math.inf:
        m = 0
        while m < n and s.t[m] <= lim + EPS:
            m += 1
        n = m
    i0 = 0
    if lo != -math.inf:
        while i0 < n and s.t[i0] < lo:
            i0 += 1
    return i0, n


def taper(tp, t):
    if not tp:
        return 1.0
    d = tp[1] - tp[0]
    if d <= 0:
        return 1.0
    return 0.08 + 0.92 * min(1.0, max(0.0, (t - tp[0]) / d))


# ---------- couleurs ----------

def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    try:
        n = int(h[:6], 16)
    except ValueError:
        n = 0
    return ((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255


def lighten(rgb, k):  # comme lighten() dans index.html
    return tuple(c + (1 - c) * k for c in rgb)


def linear(rgb):
    return tuple(srgb_to_linear(c) for c in rgb)


# ---------- matériaux ----------
# Un matériau par outil et par couleur, couleur portée par le matériau : c'est la seule façon qu'une
# texture de trait (Style : Texture) garde sa couleur. Un matériau du même nom déjà présent dans le
# fichier est réutilisé tel quel : une texture posée avant un réimport est conservée.

def rgb_hex(rgb):
    return "#%02X%02X%02X" % tuple(round(c * 255) for c in rgb)


class Materials:
    def __init__(self, gp):
        self.gp, self.slots = gp, {}

    def index(self, tool, rgb):
        name = f"dessons {tool} {rgb_hex(rgb)}"
        i = self.slots.get(name)
        if i is None:
            m = bpy.data.materials.get(name)
            if m is None:
                m = bpy.data.materials.new(name)
                bpy.data.materials.create_gpencil_data(m)
                gs = m.grease_pencil
                gs.show_stroke, gs.show_fill = True, False
                gs.color = linear(rgb) + (1.0,)
                gs.mix_stroke_factor = 1.0  # en Style Texture : la couleur reste, la texture sert de masque
            elif m.grease_pencil is None:
                bpy.data.materials.create_gpencil_data(m)
            self.gp.materials.append(m)
            i = self.slots[name] = len(self.gp.materials) - 1
        return i


# ---------- construction ----------

def build_drawing(drawing, items):
    """items : traits déjà résolus (positions, rayons, opacités, matériau)."""
    if not items:
        return
    drawing.add_strokes([len(it["rad"]) for it in items])
    attrs = drawing.attributes

    def attr(name, typ, dom):
        a = attrs.get(name)
        return a if a is not None else attrs.new(name, typ, dom)

    pos, rad, opa, mat = [], [], [], []
    for it in items:
        pos += it["pos"]
        rad += it["rad"]
        opa += it["opa"]
        mat.append(it["mat"])
    attrs["position"].data.foreach_set("vector", pos)
    attr("radius", "FLOAT", "POINT").data.foreach_set("value", rad)
    attr("opacity", "FLOAT", "POINT").data.foreach_set("value", opa)
    attr("material_index", "INT", "CURVE").data.foreach_set("value", mat)
    drawing.tag_positions_changed()


def resolve(s, v, i0, n, to_world, px, mats):
    """Trait visible → un trait Grease Pencil, ou cinq pour un néon (halo, corps, cœur)."""
    a = s.op * v[0]
    if a <= 0.003:
        return []
    tp = v[3]
    pos, w = [], []
    for i in range(i0, n):
        pos += to_world(s.x[i], s.y[i])
        wi = s.size * (0.12 + 0.88 * s.p[i]) if s.pr else s.size
        w.append(max(0.3, wi * taper(tp, s.t[i])) * 0.5 * px)  # rayon en mètres
    rgb = hex_rgb(s.c)
    k = len(w)
    if not s.neon:
        return [dict(pos=pos, rad=w, opa=[a] * k, mat=mats.index("Plume", rgb))]
    # halo : dans l'appli, un flou d'ombre de size × 1.6 ; ici trois traits de plus en plus larges et transparents
    # (la « douceur » des traits Grease Pencil rend un halo large presque invisible)
    halo = s.size * 1.1 * px
    m_halo = mats.index("Néon halo", rgb)
    return [
        dict(pos=pos, rad=[r + halo * f for r in w], opa=[a * 0.16] * k, mat=m_halo)
        for f in (1.0, 0.66, 0.33)
    ] + [
        dict(pos=pos, rad=w, opa=[a] * k, mat=mats.index("Néon", rgb)),
        dict(pos=pos, rad=[r * 0.4 for r in w], opa=[a] * k, mat=mats.index("Néon cœur", lighten(rgb, 0.75))),
    ]


def find_video(json_path, name):
    folder = os.path.dirname(json_path)
    if name:
        cand = os.path.join(folder, os.path.basename(name))
        if os.path.isfile(cand):
            return cand
    stem = os.path.splitext(os.path.basename(json_path))[0].replace("_dessons_anima", "")
    for f in sorted(os.listdir(folder)):
        b, e = os.path.splitext(f)
        if e.lower() in VIDEO_EXT and re.sub(r"[^\w\-]+", "_", b)[:60] == stem:  # même nom que baseName() dans index.html
            return os.path.join(folder, f)
    return None


def import_project(context, path, height=2.0, setup_scene=True, add_camera=True, video_bg=True):
    o, strokes = load_project(path)
    fps = float(o.get("fps") or 30)
    vw, vh = float(o.get("w") or 1920), float(o.get("h") or 1080)
    dur = float(o.get("dur") or 0)
    if not strokes:
        raise ValueError("Le projet ne contient aucun trait")
    if dur <= 0:
        dur = max(s.t1 for s in strokes) + 1 / fps
    N = min(65000, max(1, round(dur * fps)))
    px = height / vh  # mètres par pixel de la vidéo

    def to_world(x, y):
        return ((x - vw / 2) * px, 0.0, (vh / 2 - y) * px)

    name = os.path.splitext(os.path.basename(o.get("name") or path))[0] or "dessons_anima"
    gp = bpy.data.grease_pencils.new(name)
    mats = Materials(gp)
    layer = gp.layers.new("Traits")
    layer.use_lights = False  # couleurs à plat, comme dans l'appli, quel que soit l'éclairage de la scène
    ob = bpy.data.objects.new(name, gp)
    context.collection.objects.link(ob)

    # une image clé par image vidéo dont le contenu change ; Grease Pencil garde l'image précédente sinon
    prev_sig = None
    keys = 0
    for i in range(N):
        T = (i + 0.5) / fps
        vis, sig = [], []
        for idx, s in enumerate(strokes):
            v = vis_info(s, T, fps)
            if v is None:
                continue
            i0, n = visible_range(s, v)
            if n - i0 <= 0 or s.op * v[0] <= 0.003:
                continue
            vis.append((s, v, i0, n))
            sig.append((idx, i0, n, round(v[0], 4), v[3] and (round(v[3][0], 5), round(v[3][1], 5))))
        sig = tuple(sig)
        if sig == prev_sig:
            continue
        prev_sig = sig
        fr = layer.frames.new(i + 1)
        items = []
        for s, v, i0, n in vis:
            items += resolve(s, v, i0, n, to_world, px, mats)
        build_drawing(fr.drawing, items)
        keys += 1

    scene = context.scene
    if setup_scene:
        scene.render.fps = max(1, round(fps))
        scene.render.fps_base = scene.render.fps / fps
        scene.render.resolution_x, scene.render.resolution_y = int(vw), int(vh)
        scene.render.resolution_percentage = 100
        scene.frame_start, scene.frame_end = 1, N
        scene.render.film_transparent = True
        try:  # AgX/Filmic ternissent les couleurs vives : le dessin doit sortir comme dans l'appli
            scene.view_settings.view_transform = "Standard"
            scene.view_settings.look = "None"
        except TypeError:
            pass
    if add_camera:
        cam_data = bpy.data.cameras.new(name + " caméra")
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = max(vw, vh) * px
        cam = bpy.data.objects.new(name + " caméra", cam_data)
        cam.location = (0.0, -10.0, 0.0)
        cam.rotation_euler = (math.pi / 2, 0.0, 0.0)
        context.collection.objects.link(cam)
        scene.camera = cam
        video = find_video(path, o.get("name")) if video_bg else None
        if video:
            try:
                clip = bpy.data.movieclips.load(video, check_existing=True)
                cam_data.show_background_images = True
                bg = cam_data.background_images.new()
                bg.source = "MOVIE_CLIP"
                bg.clip = clip
                bg.alpha = 1.0
            except RuntimeError:
                video = None

    for other in context.selected_objects:
        other.select_set(False)
    ob.select_set(True)
    context.view_layer.objects.active = ob
    return ob, len(strokes), keys, N, video if add_camera else None


# ---------- interface ----------

class IMPORT_OT_dessons_anima(bpy.types.Operator, ImportHelper):
    """Importer un projet dessons_anima en Grease Pencil animé"""
    bl_idname = "import_scene.dessons_anima"
    bl_label = "Importer dessons_anima"
    bl_options = {"REGISTER", "UNDO"}

    filename_ext = ".json"
    filter_glob: StringProperty(default="*.json", options={"HIDDEN"})
    height: FloatProperty(name="Hauteur de l'image", description="Hauteur de la vidéo dans la scène", default=2.0, min=0.01, soft_max=100, unit="LENGTH")
    setup_scene: BoolProperty(name="Régler la scène", description="Cadence, résolution, durée et fond transparent d'après le projet", default=True)
    add_camera: BoolProperty(name="Ajouter une caméra", description="Caméra orthographique cadrée sur la vidéo", default=True)
    video_bg: BoolProperty(name="Vidéo en fond de caméra", description="Si la vidéo est dans le même dossier que le .json", default=True)

    def execute(self, context):
        try:
            ob, n, keys, N, video = import_project(context, self.filepath, self.height, self.setup_scene, self.add_camera, self.video_bg)
        except (OSError, ValueError, KeyError, TypeError) as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        msg = f"{n} traits importés · {keys} images clés sur {N} images"
        if self.add_camera and self.video_bg:
            msg += " · vidéo en fond" if video else " · vidéo introuvable à côté du .json"
        self.report({"INFO"}, msg)
        return {"FINISHED"}


def menu_func_import(self, context):
    self.layout.operator(IMPORT_OT_dessons_anima.bl_idname, text="dessons_anima (.json)")


def register():
    bpy.utils.register_class(IMPORT_OT_dessons_anima)
    bpy.types.TOPBAR_MT_file_import.append(menu_func_import)


def unregister():
    bpy.types.TOPBAR_MT_file_import.remove(menu_func_import)
    bpy.utils.unregister_class(IMPORT_OT_dessons_anima)


if __name__ == "__main__":
    register()
