"""
assets.py — CAPA 4 del juego.
Carga centralizada con cache. Si una imagen no existe, devuelve fallback de
color para que el juego no se rompa durante el desarrollo.

NUEVO:
  - load_anim(folder, frames, alto): carga un set de frames manteniendo el
    aspect ratio. Devuelve dict {nombre_frame: Surface}.
  - load_sprite_h(path, alto): carga un sprite escalando por altura (mantiene
    aspect ratio en X automáticamente).
"""
import os
import pygame
import config


_cache = {}


def _superficie_fallback(tam, color, texto=""): # Devuelve una Surface de color sólido, con el nombre del asset (si se da).
    surf = pygame.Surface(tam, pygame.SRCALPHA)
    surf.fill(color)
    if texto:
        try:
            f = pygame.font.SysFont("arial", 14, bold=True)
            t = f.render(texto, True, (255, 255, 255))
            surf.blit(t, ((tam[0] - t.get_width()) // 2,
                          (tam[1] - t.get_height()) // 2))
        except Exception:
            pass
    return surf


# ============================================================
def _cargar_raw(ruta): # Devuelve la imagen sin escalar, o None si no existe o falla al cargar.
  
    if not os.path.exists(ruta):
        return None
    try:
        return pygame.image.load(ruta).convert_alpha()
    except Exception as e:
        print(f"[assets] error cargando {ruta}: {e}")
        return None


# ============================================================
def load_sprite_h(ruta, alto, fallback_color=(150, 100, 100), nombre="?"): # frames individuales, o items (piedra, honda, etc)
   
    clave = ("h", ruta, alto)
    if clave in _cache:
        return _cache[clave]
    raw = _cargar_raw(ruta)
    if raw is None:
        ancho = int(alto * 0.6)
        surf = _superficie_fallback((ancho, alto), fallback_color, nombre)
    else:
        w, h = raw.get_size()
        nuevo_ancho = max(2, int(w * (alto / h)))
        surf = pygame.transform.smoothscale(raw, (nuevo_ancho, alto))
    _cache[clave] = surf
    return surf


def load_anim(carpeta, frames, alto, fallback_color=(150, 100, 100)): # animaciones con múltiples frames (wayra, puma, condor)
  
    out = {}
    for estado, archivo in frames:
        ruta = os.path.join(carpeta, f"{archivo}.png")
        out[estado] = load_sprite_h(ruta, alto, fallback_color, estado)
    return out


# ============================================================
def cargar_fondo(nombre):  #
    clave = ("fondo", nombre)
    if clave in _cache:
        return _cache[clave]
    ruta = os.path.join(config.BACKGROUNDS, f"{nombre}.png")
    raw = _cargar_raw(ruta)
    if raw is None:
        surf = _superficie_fallback((config.ANCHO, config.ALTO),
                                      (40, 60, 90), nombre)
    else:
        surf = pygame.transform.smoothscale(raw, (config.ANCHO, config.ALTO))
    _cache[clave] = surf
    return surf


# ============================================================
# Wrapper compatible con la versión anterior (lo usan guerrero/rumi)
def cargar_sprite(nombre, tam, color_fb=(160, 80, 80)): # Carga un sprite individual con tamaño fijo (sin mantener aspect ratio). Solo para assets antiguos.
    for ext in ("png", "jpeg", "jpg"):
        ruta = os.path.join(config.SPRITES, f"{nombre}.{ext}")
        if os.path.exists(ruta):
            raw = _cargar_raw(ruta)
            if raw is not None:
                return pygame.transform.smoothscale(raw, tam)
    return _superficie_fallback(tam, color_fb, nombre)


# ============================================================
WAYRA_FRAMES = [
    ("parado", "wayra-parado"),
    ("corriendo", "wayra-corriendo"),
    ("saltando", "wayra-saltando"),
    ("descendiendo", "wayra-descendiendo"),
    ("tirando", "wayra-tirando-piedra"),
    ("ataque_final", "wayra-ataque-final"),
]
PUMA_FRAMES = [
    ("tranquilo", "puma-tranquilo"),
    ("corriendo", "puma-corriendo"),
    ("saltando", "puma-saltando"),
    ("rugiendo", "puma-rugiendo"),
]
CONDOR_FRAMES = [
    ("volando", "condor-volando"),
    ("descendiendo", "condor-descendiendo"),
    ("enpicada", "condor-enpicada"),
    ("atacando", "condor-atacando"),
]


def cargar_anim_wayra(alto=110):
    return load_anim(os.path.join(config.SPRITES, "personaje-principal"),
                     WAYRA_FRAMES, alto)


def cargar_anim_puma(alto=72):
    return load_anim(os.path.join(config.SPRITES, "enemigos"),
                     PUMA_FRAMES, alto)


def cargar_anim_condor(alto=78):
    return load_anim(os.path.join(config.SPRITES, "enemigos"),
                     CONDOR_FRAMES, alto)


def cargar_piedra(alto=22):
    ruta = os.path.join(config.SPRITES, "personaje-principal",
                         "piedra-de-wayra.png")
    return load_sprite_h(ruta, alto, fallback_color=(180, 180, 180),
                          nombre="piedra")


# ============================================================
def todas():
    """Precarga todos los assets en cache."""
    for f in ["valle", "apurimac", "selva", "altiplano", "ingapirca"]:
        cargar_fondo(f)
    cargar_anim_wayra()
    cargar_anim_puma()
    cargar_anim_condor()
    cargar_piedra()
    cargar_sprite("guerrero", (60, 96), color_fb=(160, 60, 60))
    cargar_sprite("rumi", (160, 200), color_fb=(120, 60, 110))
