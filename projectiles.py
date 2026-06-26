"""
projectiles.py — Honda (parabólica con rebotes), Boleadora (recta), Flecha enemiga.
Sem 6  — Proyectiles como vectores: vx = v cos θ ; vy = v sen θ
Sem 7  — Composición angular en spreads: θ_i = θ_0 + i·Δθ
Sem 9  — Reflexión en muros incas: v' = v - 2(v·n̂)n̂
"""
import math
import pygame
import config
import assets
from physics import (vector_desde_angulo, reflejar, normal_desde_aabb)


# ============================================================
class Proyectil:    # Clase base para proyectiles. No se instancia directamente, sino que se hereda para crear tipos específicos como Honda, Boleadora y Flecha. Define la estructura común de un proyectil: posición (x, y), velocidad (vx, vy), color, radio de colisión, vida útil (tiempo antes de auto-destruirse), si es amistoso o enemigo, daño que inflige, y si está vivo o no. También tiene métodos para obtener su caja de colisión (rect), actualizar su estado cada frame (moverse, aplicar física, detectar colisiones) y dibujarse en pantalla.

    def __init__(self, x, y, vx, vy, color, radio=6, vida=4.0,
                 amistoso=True, dano=1):
        self.x = float(x)
        self.y = float(y)
        self.vx = vx
        self.vy = vy
        self.color = color
        self.radio = radio
        self.vida = vida       # segundos antes de auto-destruirse
        self.amistoso = amistoso  # True = de Wayra, False = de un enemigo
        self.dano = dano
        self.viva = True

    def rect(self):
        """Caja de colisión cuadrada centrada en (x, y)."""
        r = self.radio
        return pygame.Rect(int(self.x - r), int(self.y - r), r * 2, r * 2)

    def actualizar(self, dt, solidos, ancho_mundo, alto_mundo):
        # Movimiento rectilíneo uniforme (sin gravedad en la base).
        # Las subclases que SÍ sienten gravedad (Honda) modifican vy antes.
        self.x += self.vx * dt
        self.y += self.vy * dt
        # cuenta atrás de vida
        self.vida -= dt
        if self.vida <= 0:
            self.viva = False
        # si sale por fuera del mundo (con margen) se mata para no gastar CPU
        if self.x < -50 or self.x > ancho_mundo + 50 \
                or self.y > alto_mundo + 50:
            self.viva = False

    def dibujar(self, surf, camara_x):
        pygame.draw.circle(
            surf, self.color, (int(self.x - camara_x), int(self.y)), self.radio)


# ============================================================
class Honda(Proyectil): # Proyectil de Wayra con trayectoria parabólica y rebotes. Sem 3 — parábola con gravedad; Sem 9 — rebote con reflexión vectorial; Sem 14 — proyectiles enemigos con dirección angular fija (Flecha).
  
    _sprite = None

    def __init__(self, x, y, theta, viento=(0, 0)):
        # ---- DESCOMPOSICIÓN ANGULAR (Sem 2) ----
        # theta viene del apuntado al mouse (Wayra → cursor).
        # Convertimos rapidez escalar V en vector (vx, vy):
        #     vx = V·cos(θ)   ;   vy = V·sen(θ)
        # Así la piedra sale exactamente HACIA donde apunta el cursor.
        vx, vy = vector_desde_angulo(theta, config.HONDA_VELOCIDAD)
        # Sem 4 — En el Nivel 4 (Altiplano) el viento es un vector
        # constante (-90, 0) que se SUMA a la velocidad inicial → desvía
        # los proyectiles hacia la izquierda.
        vx += viento[0]
        vy += viento[1]
        super().__init__(x, y, vx, vy, config.COLOR_HONDA, radio=10, vida=3.0)
        self.rebotes = config.HONDA_REBOTES
        self.gravedad = config.G * 0.55  # menos gravedad → parábola más suave
        self.angulo_sprite = 0.0
        if Honda._sprite is None:
            Honda._sprite = assets.cargar_piedra(alto=22)

    def actualizar(self, dt, solidos, ancho_mundo, alto_mundo):
        # 1) Gravedad: incrementamos vy. Como vy es velocidad vertical
        #    y la gravedad apunta hacia abajo (+y en pantalla), sólo sumamos.
        #    Esto convierte la trayectoria recta inicial en PARÁBOLA.
        self.vy += self.gravedad * dt
        self.angulo_sprite += dt * 8  # la piedra rota visualmente al volar

        # 2) Posición tentativa para ESTE frame.
        nueva_x = self.x + self.vx * dt
        nueva_y = self.y + self.vy * dt
        prox_rect = pygame.Rect(int(nueva_x - self.radio),
                                int(nueva_y - self.radio),
                                self.radio * 2, self.radio * 2)
        # 3) ¿Choca contra algún muro inca? (busca el primer impacto)
        impacto = None
        for s in solidos:
            if prox_rect.colliderect(s):
                impacto = s
                break
        if impacto is not None and self.rebotes > 0:
            # SEM 9 — REBOTE.
            # Calculamos la normal n̂ de la cara contra la que chocó y
            # aplicamos la fórmula de reflexión:
            #     v' = v - 2·(v·n̂)·n̂
            # Esto hace que la piedra rebote como una pelota de squash.
            nx, ny = normal_desde_aabb(impacto, (self.x, self.y))
            self.vx, self.vy = reflejar(self.vx, self.vy, nx, ny)
            # despegamos la piedra del muro 4px para que no se quede
            # "pegada" reflejando una y otra vez en el mismo frame
            self.x += nx * 4
            self.y += ny * 4
            self.rebotes -= 1
        elif impacto is not None:
            # ya gastó los 2 rebotes → muere al impactar
            self.viva = False
        else:
            # sin colisión: avanza normal
            self.x = nueva_x
            self.y = nueva_y
        self.vida -= dt
        if self.vida <= 0 or self.y > alto_mundo + 50:
            self.viva = False

    def dibujar(self, surf, camara_x):
        if Honda._sprite is not None:
            spr = pygame.transform.rotate(
                Honda._sprite, math.degrees(self.angulo_sprite))
            sw, sh = spr.get_size()
            surf.blit(spr, (int(self.x - camara_x) - sw // 2,
                            int(self.y) - sh // 2))
        else:
            super().dibujar(surf, camara_x)


# ============================================================
class Boleadora(Proyectil): # Proyectil de Wayra con trayectoria rectilínea y sin rebotes, pero que aplica stun a los enemigos. Sem 5 — proyectil enemigo con dirección angular fija (Flecha).
 
    def __init__(self, x, y, theta, viento=(0, 0)):
        # Mismo truco que la honda: (cos θ, sen θ) × rapidez = vector v.
        vx, vy = vector_desde_angulo(theta, config.BOLEADORA_VELOCIDAD)
        vx += viento[0]
        vy += viento[1]
        super().__init__(x, y, vx, vy, config.COLOR_BOLEADORA, radio=8, vida=2.5)
        self.aplica_stun = True

    def actualizar(self, dt, solidos, ancho_mundo, alto_mundo):
        super().actualizar(dt, solidos, ancho_mundo, alto_mundo)
        for s in solidos:
            if self.rect().colliderect(s):
                self.viva = False
                break

    def dibujar(self, surf, camara_x):
        # dos bolas unidas por una cuerda — estética liwi
        cx, cy = int(self.x - camara_x), int(self.y)
        pygame.draw.circle(surf, self.color, (cx - 6, cy), 5)
        pygame.draw.circle(surf, self.color, (cx + 6, cy), 5)
        pygame.draw.line(surf, (60, 30, 10), (cx - 6, cy), (cx + 6, cy), 2)


# ============================================================
class Flecha(Proyectil):  #     Proyectil ENEMIGO con trayectoria rectilínea y sin rebotes, usado por el jefe Rumi Ñahui en sus ataques. Sem 5 — proyectil enemigo con dirección angular fija (Flecha).
    def __init__(self, x, y, theta, velocidad=520):
        vx, vy = vector_desde_angulo(theta, velocidad)
        super().__init__(x, y, vx, vy, config.COLOR_FLECHA,
                         radio=4, vida=3.0, amistoso=False)
        self.theta = theta

    def dibujar(self, surf, camara_x):
        cx, cy = int(self.x - camara_x), int(self.y)
        ex = int(cx + 14 * math.cos(self.theta))
        ey = int(cy + 14 * math.sin(self.theta))
        pygame.draw.line(surf, self.color, (cx, cy), (ex, ey), 3)
        pygame.draw.circle(surf, (255, 230, 100), (ex, ey), 3)


# ============================================================
class Laser(Proyectil): # Proyectil de Wayra con trayectoria rectilínea, alta velocidad y capacidad de PERFORAR varios enemigos. Sem 6 — vector de velocidad vx = V·cosθ ; vy = V·senθ. A diferencia de la Honda y la Boleadora, el Laser NO muere en su primer impacto: lleva un contador de "hits" contra enemigos DISTINTOS y se autodestruye cuando ese contador llega a su máximo (config.LASER_HITS_MAX), o cuando supera su alcance máximo (config.LASER_ALCANCE), lo que ocurra primero.

    def __init__(self, x, y, theta, viento=(0, 0)):
        # Mismo truco vectorial que la Honda y la Boleadora:
        #     vx = V·cosθ ; vy = V·senθ
        vx, vy = vector_desde_angulo(theta, config.LASER_VELOCIDAD)
        vx += viento[0]
        vy += viento[1]
        super().__init__(x, y, vx, vy, config.COLOR_LASER, radio=5, vida=2.0)
        self.theta = theta
        self.x_inicial = float(x)
        self.y_inicial = float(y)
        self.distancia_recorrida = 0.0
        self.hits = 0                       # impactos contra enemigos distintos
        self.hits_max = config.LASER_HITS_MAX
        self.enemigos_golpeados = set()     # ids de enemigos ya perforados

    def distancia_restante(self):
        """Cuánto le queda de alcance antes de autodestruirse por distancia."""
        return max(0.0, config.LASER_ALCANCE - self.distancia_recorrida)

    def registrar_impacto(self, enemigo):
        """Se llama desde main.py cuando el rayo colisiona contra un enemigo
        que todavía no había sido perforado por ESTE disparo. Cuenta el hit
        y, si se llega a hits_max, el rayo se destruye (deja de perforar)."""
        if id(enemigo) in self.enemigos_golpeados:
            return False  # ya iba atravesando a este mismo enemigo, no recontar
        self.enemigos_golpeados.add(id(enemigo))
        self.hits += 1
        if self.hits >= self.hits_max:
            self.viva = False
        return True

    def actualizar(self, dt, solidos, ancho_mundo, alto_mundo):
        # Movimiento rectilíneo uniforme — el láser no siente gravedad ni rebota.
        paso_x = self.vx * dt
        paso_y = self.vy * dt
        self.x += paso_x
        self.y += paso_y
        # acumulamos la distancia recorrida con el módulo del desplazamiento:
        #     d = sqrt(Δx² + Δy²)
        self.distancia_recorrida += math.hypot(paso_x, paso_y)

        # ALCANCE MÁXIMO: si ya recorrió config.LASER_ALCANCE px, se apaga,
        # aunque todavía no haya gastado sus 3 hits ni su tiempo de vida.
        if self.distancia_recorrida >= config.LASER_ALCANCE:
            self.viva = False

        # el láser SÍ choca contra muros/plataformas sólidas (no las perfora)
        if self.rect().collidelist(solidos) != -1:
            self.viva = False

        self.vida -= dt
        if self.vida <= 0:
            self.viva = False
        if self.x < -50 or self.x > ancho_mundo + 50 \
                or self.y > alto_mundo + 50:
            self.viva = False

    def dibujar(self, surf, camara_x):
        # el rayo se dibuja como una línea desde su origen hasta su posición
        # actual, dando la sensación de un disparo instantáneo y continuo.
        ox = int(self.x_inicial - camara_x)
        oy = int(self.y_inicial)
        cx = int(self.x - camara_x)
        cy = int(self.y)
        pygame.draw.line(surf, self.color, (ox, oy), (cx, cy), 4)
        # halo más claro encima, para dar sensación de brillo
        pygame.draw.line(surf, (255, 180, 180), (ox, oy), (cx, cy), 1)
        pygame.draw.circle(surf, (255, 220, 220), (cx, cy), self.radio)


# ============================================================
def disparar_spread(clase_proyectil, x, y, theta_base, n, delta_theta, # Dispara un "spread" de proyectiles, es decir, n proyectiles equiespaciados en un rango angular centrado en theta_base. El ángulo de cada proyectil se calcula como:
                    *args, **kwargs):
    
    out = []
    centro = (n - 1) / 2.0
    for i in range(n):
        theta = theta_base + (i - centro) * delta_theta
        out.append(clase_proyectil(x, y, theta, *args, **kwargs))
    return out


def disparar_radial(clase_proyectil, x, y, n, *args, **kwargs): # Dispara n proyectiles equiespaciados en 360° alrededor del punto (x, y). El ángulo de cada proyectil se calcula como:
 
    out = []
    for i in range(n):
        theta = (2 * math.pi * i) / n
        out.append(clase_proyectil(x, y, theta, *args, **kwargs))
    return out