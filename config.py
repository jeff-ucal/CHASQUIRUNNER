import os

# ======= Pantalla =======
ANCHO = 1280
ALTO = 720
FPS = 60
TITULO = "Chasqui Runner: Mensajero del Imperio"

# ======= Física =======
G = 1800.0          # gravedad px/s^2 
FRICCION = 0.85     # fricción terreno normal
FRICCION_HIELO = 0.985  # deslizamiento alto
PISO_Y = ALTO - 90  # altura del piso por defecto

# ======= Jugador =======
WAYRA_VEL = 380.0
WAYRA_VEL_SALTO = 820.0
WAYRA_HP_MAX = 5
WAYRA_ONDA_CD = 8.0
WAYRA_ONDA_RADIO = 220
WAYRA_ONDA_DURACION = 0.45

# ======= Armas =======
HONDA_VELOCIDAD = 900.0
HONDA_REBOTES = 2          
BOLEADORA_VELOCIDAD = 700.0
STUN_DURACION = 2.0        

# ======= Láser =======
LASER_VELOCIDAD = 1400.0   # rapidez del rayo, px/s
LASER_ALCANCE = 600        # distancia máxima recorrida antes de autodestruirse
LASER_HITS_MAX = 3         # cantidad de enemigos distintos que puede perforar
LASER_CD = 0.6             # cooldown entre disparos, en segundos

# ======= Colores (paleta andina) =======
COLOR_FONDO = (12, 16, 28)
COLOR_PISO = (90, 56, 32)
COLOR_HUD = (245, 220, 130)
COLOR_VIDA = (220, 60, 60)
COLOR_VIDA_FONDO = (60, 20, 20)
COLOR_QUIPU = (235, 195, 90)
COLOR_BLANCO = (245, 245, 245)
COLOR_NEGRO = (10, 10, 10)
COLOR_TELEGRAPH = (255, 60, 60)   
COLOR_VISION = (255, 230, 90)     
COLOR_HONDA = (180, 180, 180)
COLOR_BOLEADORA = (200, 110, 60)
COLOR_FLECHA = (220, 80, 40)
COLOR_LASER = (255, 40, 40)
COLOR_VIENTO = (180, 220, 255)
COLOR_AGUA = (80, 160, 220)
COLOR_PUENTE = (140, 90, 50)
COLOR_MURO_INCA = (110, 100, 95)

# ======= Rutas =======
RAIZ = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(RAIZ, "assets")
SPRITES = os.path.join(ASSETS, "sprites")
BACKGROUNDS = os.path.join(ASSETS, "backgrounds")
ITEMS_DIR = os.path.join(ASSETS, "items")

# ======= Estados de juego =======
ESTADO_MENU = "menu"
ESTADO_SELECCION = "seleccion"
ESTADO_JUGAR = "jugar"
ESTADO_PAUSA = "pausa"
ESTADO_GAME_OVER = "game_over"
ESTADO_VICTORIA = "victoria"
ESTADO_TRANSICION = "transicion"