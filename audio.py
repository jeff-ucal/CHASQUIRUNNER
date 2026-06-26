
import os
import pygame
import config


_sfx_cache = {}
_inicializado = False
_musica_actual = None
_volumen_master = 1.0
# Música POR DEBAJO de los SFX: la voz/golpes deben oírse más que el BGM
_volumen_musica = 0.30
_volumen_sfx = 0.95


class _SilentSound: # Dummy Sound que no hace nada, para evitar checks de "si el mixer está inicializado" en cada play()
  
    def play(self, *a, **kw):
        pass

    def set_volume(self, v):
        pass


def inicializar():  # Inicializa el mixer de audio. Devuelve True si se pudo usar audio, False si hubo un error (en cuyo caso play() no hará nada).    
  
    global _inicializado
    if _inicializado:
        return True
    try:
        # buffer 1024 evita "skips" (underruns) en máquinas modestas
        pygame.mixer.pre_init(frequency=44100, size=-16, channels=2,
                               buffer=1024)
        pygame.mixer.init()
        pygame.mixer.set_num_channels(24)
        _inicializado = True
        return True
    except Exception as e:
        print(f"[audio] mixer no inicializó: {e}")
        _inicializado = False
        return False


# ============================================================
def _cargar_sfx(nombre): # Devuelve un Sound cargado por nombre (sin extensión), o un _SilentSound si no se pudo cargar (por error o porque el mixer no está inicializado). Usa cache.
    if nombre in _sfx_cache:
        return _sfx_cache[nombre]
    if not _inicializado:
        _sfx_cache[nombre] = _SilentSound()
        return _sfx_cache[nombre]
    for ext in ("wav", "ogg", "mp3"):
        ruta = os.path.join(config.ASSETS, "sounds", f"{nombre}.{ext}")
        if os.path.exists(ruta):
            try:
                s = pygame.mixer.Sound(ruta)
                s.set_volume(_volumen_sfx * _volumen_master)
                _sfx_cache[nombre] = s
                return s
            except Exception as e:
                print(f"[audio] error cargando {ruta}: {e}")
    _sfx_cache[nombre] = _SilentSound()
    return _sfx_cache[nombre]


def play(nombre, volumen=1.0):
    """Reproduce un SFX por nombre (sin extensión)."""
    s = _cargar_sfx(nombre)
    try:
        s.set_volume(volumen * _volumen_sfx * _volumen_master)
        s.play()
    except Exception:
        pass


# ============================================================
def musica(nombre, loop=-1, fadein_ms=500): # Reproduce una música de fondo por nombre (sin extensión). Si no se pudo cargar, detiene la música actual. loop=-1 para repetir indefinidamente, 0 para no repetir.

    global _musica_actual
    if not _inicializado:
        return
    if _musica_actual == nombre:
        return
    for ext in ("ogg", "mp3", "wav"):
        ruta = os.path.join(config.ASSETS, "music", f"{nombre}.{ext}")
        if os.path.exists(ruta):
            try:
                pygame.mixer.music.stop()
                pygame.mixer.music.load(ruta)
                pygame.mixer.music.set_volume(_volumen_musica * _volumen_master)
                pygame.mixer.music.play(loops=loop, fade_ms=fadein_ms)
                _musica_actual = nombre
                return
            except Exception as e:
                print(f"[audio] error con música {ruta}: {e}")
                _musica_actual = None
                return
    # archivo no existe: parar lo que esté sonando
    try:
        pygame.mixer.music.stop()
    except Exception:
        pass
    _musica_actual = None


def detener_musica(fadeout_ms=400):
    if not _inicializado:
        return
    try:
        pygame.mixer.music.fadeout(fadeout_ms)
    except Exception:
        pass


def set_volumen_master(v):
    global _volumen_master
    _volumen_master = max(0.0, min(1.0, v))
    try:
        pygame.mixer.music.set_volume(_volumen_musica * _volumen_master)
    except Exception:
        pass


def set_volumen_musica(v):
    global _volumen_musica
    _volumen_musica = max(0.0, min(1.0, v))
    try:
        pygame.mixer.music.set_volume(_volumen_musica * _volumen_master)
    except Exception:
        pass


def set_volumen_sfx(v):
    global _volumen_sfx
    _volumen_sfx = max(0.0, min(1.0, v))


# ============================================================
def precargar_todo(): # Carga todos los SFX definidos en esta función al inicio del juego, para evitar pausas durante el juego por carga de audio. No hace nada si el mixer no se pudo inicializar.
    
    if not _inicializado:
        return
    for nombre in ("honda", "boleadora", "salto", "dano", "quipu", "coca",
                    "onda", "golpe", "boss_telegraph", "victoria", "gameover"):
        _cargar_sfx(nombre)
