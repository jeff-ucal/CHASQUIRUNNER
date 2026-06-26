import math
import random
import pygame
import config
import assets
from physics import (angulo_entre, normalizar, distancia,
                     punto_en_cono, raycast_aabb, oscilacion,
                     punto_circular)
from projectiles import Flecha, disparar_spread


# ============================================================
class Enemigo: # Clase base para enemigos. Tiene posición, vida, sprite (opcional), y lógica para recibir daño y dibujarse. No tiene comportamiento específico, eso lo definen las subclases.
    def __init__(self, x, y, w, h, hp, sprite_name=None, color=(170, 60, 60)):
        self.rect = pygame.Rect(x, y, w, h)
        self.hp = hp
        self.viva = True
        self.color = color
        self.stun_t = 0.0
        self.tipo = "enemigo"
        self.dano_contacto = 1
        if sprite_name:
            self.sprite = assets.cargar_sprite(sprite_name, (w, h),
                                                color_fb=color)
        else:
            self.sprite = None

    def rect_hit(self): # Devuelve el rectángulo para detectar colisiones con el jugador. Puede ser distinto al rect del sprite para facilitar el juego.
        return self.rect

    def recibir_dano(self, n=1, stun=False): # El enemigo recibe daño. Si stun=True, se aturde (salta la animación de recibir daño y no ataca durante un momento). Si la vida llega a 0, muere.
        self.hp -= n
        if self.hp <= 0:
            self.viva = False
        if stun:
            self.stun_t = config.STUN_DURACION

    def dibujar(self, surf, camara_x): # Dibuja el enemigo en la pantalla. camara_x es el desplazamiento horizontal de la cámara (para dibujar en la posición correcta).
        if self.sprite:
            surf.blit(self.sprite, (self.rect.x - camara_x, self.rect.y))
        else:
            r = self.rect.copy()
            r.x -= camara_x
            pygame.draw.rect(surf, self.color, r, border_radius=6)
        # barra de vida pequeña
        if self.hp > 0:
            ancho = self.rect.width
            ratio = max(0, self.hp) / max(1, self._hp_max())
            x = self.rect.x - camara_x
            y = self.rect.y - 8
            pygame.draw.rect(surf, (40, 0, 0), (x, y, ancho, 4))
            pygame.draw.rect(surf, (220, 60, 60), (x, y, int(ancho * ratio), 4))
        if self.stun_t > 0:
            f = pygame.font.SysFont("arial", 14, bold=True)
            txt = f.render("✦", True, (255, 230, 90))
            surf.blit(txt, (self.rect.centerx - camara_x - 4, self.rect.y - 22))

    def _hp_max(self):
        return getattr(self, "hp_max", self.hp + 1)


# ============================================================
class GuerreroRebelde(Enemigo): # Enemigo básico del Nivel 1 (Sierra). Patrulla A↔B. Si ve a Wayra, dispara flechas (eventualmente en spread).
    
    def __init__(self, x, y, ax, bx, con_arco=False):
        super().__init__(x, y, 54, 88, hp=2, sprite_name="guerrero",
                         color=(160, 60, 60))
        self.ax = ax
        self.bx = bx
        self.dir = 1
        self.vel = 90
        self.con_arco = con_arco
        self.cd_disparo = 1.5
        self.rango = 380
        self.semiangulo = math.radians(35)
        self.hp_max = 2
        self.tipo = "guerrero"

    def actualizar(self, dt, jugador, solidos, lista_proyectiles, ancho_mundo): # Actualiza el estado del enemigo cada frame. dt es el tiempo en segundos desde la última actualización. jugador es el objeto del jugador (para detectar y apuntar). solidos es la lista de objetos sólidos (para no atravesarlos con ataques). lista_proyectiles es la lista donde se deben agregar los proyectiles que el enemigo dispare. ancho_mundo es el ancho total del nivel (para limitar ataques).
        if self.stun_t > 0:
            self.stun_t -= dt
            return
        # patrullaje lineal
        self.rect.x += int(self.dir * self.vel * dt)
        if self.rect.x < self.ax:
            self.rect.x = self.ax
            self.dir = 1
        elif self.rect.x > self.bx:
            self.rect.x = self.bx
            self.dir = -1

        # cono de visión (Sem 10)
        origen = self.rect.center
        direccion = (1.0 if self.dir > 0 else -1.0, 0.0)
        ve = punto_en_cono(origen, direccion, self.semiangulo,
                           self.rango, jugador.rect.center)
        # bloqueo por muro: raycast
        if ve:
            dx = jugador.rect.centerx - origen[0]
            dy = jugador.rect.centery - origen[1]
            mag = math.hypot(dx, dy) or 1
            ux, uy = dx / mag, dy / mag
            r, t = raycast_aabb(origen, (ux, uy), mag, solidos)
            if r is not None:
                ve = False  # algo bloquea la línea de visión

        if ve and self.con_arco:
            self.cd_disparo -= dt
            if self.cd_disparo <= 0:
                theta = angulo_entre(origen, jugador.rect.center)
                # Sem 7 — ráfaga en abanico de 3 flechas
                spread = disparar_spread(
                    Flecha, origen[0], origen[1], theta,
                    n=3, delta_theta=math.radians(10), velocidad=480)
                lista_proyectiles.extend(spread)
                self.cd_disparo = 1.6


# ============================================================
class Vigia(Enemigo): # Enemigo del Nivel 2 (Ciudad). Está fijo en un lugar, pero tiene un cono de visión más amplio que el Guerrero. Si ve a Wayra, dispara flechas (sin spread).
   
    def __init__(self, x, y, mira_derecha=True):
        super().__init__(x, y, 50, 84, hp=1, sprite_name="guerrero",
                         color=(190, 130, 60))
        self.mira_derecha = mira_derecha
        self.alcance = 480
        self.semiangulo = math.radians(28)
        self.cd = 1.2
        self.alerta = 0.0
        self.hp_max = 1
        self.tipo = "vigia"

    def direccion(self):
        return (1.0 if self.mira_derecha else -1.0, 0.0)

    def actualizar(self, dt, jugador, solidos, lista_proyectiles, ancho_mundo):
        self.cd -= dt
        if self.alerta > 0:
            self.alerta -= dt
        origen = self.rect.center
        direccion = self.direccion()
        ve = punto_en_cono(origen, direccion, self.semiangulo,
                           self.alcance, jugador.rect.center)
        if ve:
            dx = jugador.rect.centerx - origen[0]
            dy = jugador.rect.centery - origen[1]
            mag = math.hypot(dx, dy) or 1
            r, _ = raycast_aabb(origen, (dx / mag, dy / mag), mag, solidos)
            if r is None and self.cd <= 0:
                theta = angulo_entre(origen, jugador.rect.center)
                lista_proyectiles.append(Flecha(*origen, theta=theta, velocidad=560))
                self.cd = 1.0
                self.alerta = 1.5

    def dibujar(self, surf, camara_x):
        # dibujo del cono visual (Sem 10)
        ox = self.rect.centerx - camara_x
        oy = self.rect.centery
        dx, dy = self.direccion()
        ang = math.atan2(dy, dx)
        n = 20
        pts = [(ox, oy)]
        for i in range(n + 1):
            a = ang - self.semiangulo + (2 * self.semiangulo * i / n)
            pts.append((ox + self.alcance * math.cos(a),
                        oy + self.alcance * math.sin(a)))
        col = (*config.COLOR_VISION, 60) if self.alerta <= 0 else (255, 80, 80, 90)
        cono = pygame.Surface((config.ANCHO, config.ALTO), pygame.SRCALPHA)
        pygame.draw.polygon(cono, col, pts)
        surf.blit(cono, (0, 0))
        super().dibujar(surf, camara_x)


# ============================================================
class Puma(Enemigo): # Enemigo del Nivel 3 (Selva). Persigue a Wayra homing (Sem 11) y salta si Wayra está por arriba. De vez en cuando ruge, quedándose quieto un momento (telegraph) antes de atacar.
  
    def __init__(self, x, y):
        super().__init__(x, y, 96, 64, hp=3, sprite_name=None,
                         color=(180, 130, 60))
        self.anims = assets.cargar_anim_puma(alto=72)
        self.hp_max = 3
        self.vel = 240            # move_speed: rapidez de desplazamiento, px/s
        self.turn_speed = 9.0     # PARÁMETRO CONFIGURABLE: velocidad de giro, rad/s
        self.angulo = 0.0         # ángulo actual de orientación (radianes)
        self.rango = 460
        self.estado_anim = "tranquilo"
        self.estado = "IDLE"
        self.tipo = "puma"
        self.dano_contacto = 1
        self.mira_derecha = True
        self.t_ruge = 0.0
        self.cooldown_salto = 0.0
        self.cd_proximo_rugido = 0.0   # próximo rugido periódico
        self.RANGO_RUGIDO = 220        # distancia "cerca de Wayra"

    def _girar_hacia(self, angulo_objetivo, dt):
        # Sem 2/11 — GIRO GRADUAL (interpolación angular).
        # Diferencia entre el ángulo objetivo y el actual, normalizada al
        # rango (-π, π] para que el puma SIEMPRE gire por el camino más
        # corto (nunca "la vuelta larga" cuando el objetivo está casi
        # detrás de él).
        diff = (angulo_objetivo - self.angulo + math.pi) % (2 * math.pi) - math.pi
        # Paso máximo que puede girar este frame, limitado por turn_speed.
        paso_max = self.turn_speed * dt
        if abs(diff) <= paso_max:
            # ya casi llegó: lo dejamos exactamente alineado (sin overshoot)
            self.angulo = angulo_objetivo
        else:
            # avanza sólo "paso_max" radianes en la dirección correcta,
            # nunca salta de golpe al ángulo final → giro suave, sin saltos.
            self.angulo += paso_max if diff > 0 else -paso_max

    def actualizar(self, dt, jugador, solidos, lista_proyectiles, ancho_mundo): # Actualiza el estado del enemigo cada frame. dt es el tiempo en segundos desde la última actualización. jugador es el objeto del jugador (para detectar y apuntar). solidos es la lista de objetos sólidos (para no atravesarlos con ataques). lista_proyectiles es la lista donde se deben agregar los proyectiles que el enemigo dispare. ancho_mundo es el ancho total del nivel (para limitar ataques).
        if self.stun_t > 0:
            self.stun_t -= dt
            self.estado_anim = "tranquilo"
            return
        d = distancia(self.rect.center, jugador.rect.center)
        if d < self.rango:
            if self.estado == "IDLE":
                self.t_ruge = 0.5  # ruge al detectar
            self.estado = "CHASE"
        elif d > self.rango * 1.4:
            self.estado = "IDLE"

        self.t_ruge = max(0.0, self.t_ruge - dt)
        self.cooldown_salto = max(0.0, self.cooldown_salto - dt)
        self.cd_proximo_rugido = max(0.0, self.cd_proximo_rugido - dt)

        # ruge periódicamente cuando está CERCA (no solo al detectar)
        if d < self.RANGO_RUGIDO and self.cd_proximo_rugido <= 0:
            self.t_ruge = 0.6
            self.cd_proximo_rugido = 1.5  # próximo rugido en 1.5 s

        if self.estado == "CHASE":
            # === HOMING CON GIRO GRADUAL (Sem 2 + Sem 11) ===
            # Paso 1 — vector "hacia Wayra" sin normalizar
            dx = jugador.rect.centerx - self.rect.centerx
            dy = jugador.rect.centery - self.rect.centery
            # Paso 2 — normalizar: û = (dx, dy) / sqrt(dx² + dy²)
            #   Esto convierte el vector en uno de longitud 1, conservando
            #   sólo la dirección. Así el puma corre SIEMPRE a la misma
            #   rapidez (vel), no más rápido cuando Wayra está lejos.
            ux, uy = normalizar(dx, dy)
            # Paso 3 — ÁNGULO OBJETIVO: a partir del vector dirección
            # unitario (ux, uy) obtenemos el ángulo con atan2(y, x). Es
            # equivalente a "desnormalizar" el vector hacia un ángulo,
            # el mismo principio inverso a vx = V·cosθ ; vy = V·senθ.
            angulo_objetivo = math.atan2(dy, dx)
            # Paso 4 — GIRO GRADUAL: en vez de orientarse de golpe hacia
            # Wayra, el ángulo actual se interpola (lerp angular) hacia
            # angulo_objetivo a razón de turn_speed rad/s.
            self._girar_hacia(angulo_objetivo, dt)
            # El sprite se voltea según hacia dónde apunta SU ÁNGULO ACTUAL
            # (no hacia dónde está Wayra). Así, mientras todavía está
            # girando, el flip del dibujo avanza EN SINCRONÍA con el giro
            # real, y nunca se ve "de espaldas" persiguiendo al jugador.
            self.mira_derecha = math.cos(self.angulo) > 0

            # diferencia angular RESTANTE entre hacia dónde mira el puma
            # ahora mismo y hacia dónde está Wayra, normalizada a (-π, π].
            diff_restante = (angulo_objetivo - self.angulo + math.pi) \
                % (2 * math.pi) - math.pi
            bien_orientado = abs(diff_restante) < math.radians(12)

            # mientras RUGE, se queda quieto cargando (telegraph al jugador)
            if self.t_ruge > 0:
                self.estado_anim = "rugiendo"
            elif not bien_orientado:
                # Paso 5a — TODAVÍA está girando: se queda PLANTADO en su
                # lugar (no avanza) y usa la animación de quieto, para
                # que no se vea "patinando" con el sprite de correr
                # mientras el cuerpo apunta hacia otro lado.
                self.estado_anim = "tranquilo"
            else:
                # Paso 5b — Ya está bien orientado (diferencia angular
                # menor a 12°): recién ahora avanza, en la dirección de
                # SU ÁNGULO ya alineado con Wayra:
                #    x_nueva = x + cos(angulo) · vel · dt
                #    y_nueva = y + sen(angulo) · vel · dt
                mov_x = math.cos(self.angulo) * self.vel * dt
                mov_y = math.sin(self.angulo) * self.vel * dt
                self.rect.x += int(mov_x)
                # si Wayra está por arriba (dy < -50), salta verticalmente
                if dy < -50 and self.cooldown_salto <= 0:
                    self.rect.y -= 14
                    self.cooldown_salto = 0.8
                    self.estado_anim = "saltando"
                else:
                    self.estado_anim = "corriendo"
        else:
            self.estado_anim = "tranquilo"

    def dibujar(self, surf, camara_x): # Dibuja el enemigo en la pantalla. camara_x es el desplazamiento horizontal de la cámara (para dibujar en la posición correcta).
        spr = self.anims.get(self.estado_anim, self.anims["tranquilo"])
        if self.mira_derecha:
            spr = pygame.transform.flip(spr, True, False)
        sw, sh = spr.get_size()
        x = self.rect.centerx - sw // 2 - camara_x
        y = self.rect.bottom - sh
        surf.blit(spr, (x, y))
        # barra de vida
        if self.hp > 0:
            ancho = self.rect.width
            ratio = max(0, self.hp) / self._hp_max()
            xb = self.rect.x - camara_x
            yb = self.rect.y - 8
            pygame.draw.rect(surf, (40, 0, 0), (xb, yb, ancho, 4))
            pygame.draw.rect(surf, (220, 60, 60),
                              (xb, yb, int(ancho * ratio), 4))
        if self.stun_t > 0:
            f = pygame.font.SysFont("arial", 14, bold=True)
            t = f.render("✦", True, (255, 230, 90))
            surf.blit(t, (self.rect.centerx - camara_x - 4,
                          self.rect.y - 22))


# ============================================================
class Condor(Enemigo): # Enemigo del Nivel 4 (Montaña). Vuela en círculos homing alrededor de Wayra (Sem 3), con cada cóndor con su propia fase para no solaparse. De vez en cuando ataca picando hacia Wayra (Sem 13) o disparando ráfagas en abanico (Sem 7).
    
    def __init__(self, x, y, fase=0.0, radio=180, omega=0.9,
                 cd_inicial=3.5, offset_seguimiento=(0, -220)):
        super().__init__(x, y, 96, 70, hp=2, sprite_name=None,
                         color=(60, 60, 70))
        self.anims = assets.cargar_anim_condor(alto=78)
        self.hp_max = 2
        self.t = 0.0
        self.radio = radio
        self.omega = omega
        self.fase = fase        # Sem 3 — A·sen(ωt + φ), φ único por cóndor
        self.estado = "CIRCULA"
        self.estado_anim = "volando"
        self.centro = (x, y - 120)
        self.objetivo_dive = None
        self.dive_t = 0.0
        self.tipo = "condor"
        self.mira_derecha = True
        # cooldown entre ataques (cada cóndor con cd_inicial distinto)
        self.cd_ataque = cd_inicial
        self.cd_min = 5.5
        # offset desde el jugador hacia donde converge el CENTRO de la órbita.
        # Diferente por cóndor → nunca se solapan, cada uno tiene su zona.
        self.offset_seguimiento = offset_seguimiento

    def actualizar(self, dt, jugador, solidos, lista_proyectiles, ancho_mundo):
        if self.stun_t > 0:
            self.stun_t -= dt
            return
        self.t += dt
        self.cd_ataque -= dt
        prev_x = self.rect.centerx
        if self.estado == "CIRCULA":
            self.estado_anim = "volando"
          
            cx_obj = jugador.rect.centerx + self.offset_seguimiento[0]
            cy_obj = jugador.rect.centery + self.offset_seguimiento[1]
            self.centro = (self.centro[0] + (cx_obj - self.centro[0]) * 0.012,
                           self.centro[1] + (cy_obj - self.centro[1]) * 0.012)
        
            px, py = punto_circular(self.centro, self.radio, self.omega,
                                     self.t, self.fase)
            self.rect.center = (int(px), int(py))
  
            if self.cd_ataque <= 0 \
                    and abs(px - jugador.rect.centerx) < 18 \
                    and len(lista_proyectiles) < 18:
            
                theta_base = math.pi / 2
                spread = disparar_spread(
                    Flecha, px, py, theta_base, n=3,
                    delta_theta=math.radians(15), velocidad=300)
                for s in spread:
                    s.color = (255, 240, 200)
                lista_proyectiles.extend(spread)
                # Tras disparar, entra en PICADA hacia donde está Wayra
                self.estado = "DIVE"
                self.estado_anim = "descendiendo"
                self.objetivo_dive = jugador.rect.center
                self.dive_t = 0.0
                self.cd_ataque = self.cd_min
        elif self.estado == "DIVE":
        
            self.dive_t += dt
            if self.objetivo_dive is None:
                self.estado = "CIRCULA"
                return
            ox, oy = self.rect.center
            tx, ty = self.objetivo_dive
            ux, uy = normalizar(tx - ox, ty - oy)
            v = 340  # rapidez de la picada (px/s) — más lenta que antes
            self.rect.x += int(ux * v * dt)
            self.rect.y += int(uy * v * dt)
            if self.dive_t > 0.7:
                self.estado_anim = "enpicada"
            if self.dive_t > 1.4 and self.rect.colliderect(
                    jugador.rect.inflate(20, 20)):
                self.estado_anim = "atacando"
            if self.dive_t > 1.7:
                self.estado = "CIRCULA"
                self.t = 0.0
        self.mira_derecha = self.rect.centerx > prev_x

    def dibujar(self, surf, camara_x):
        spr = self.anims.get(self.estado_anim, self.anims["volando"])
        if self.mira_derecha:
            spr = pygame.transform.flip(spr, True, False)
        sw, sh = spr.get_size()
        x = self.rect.centerx - sw // 2 - camara_x
        y = self.rect.centery - sh // 2
        surf.blit(spr, (x, y))
        if self.hp > 0:
            ancho = self.rect.width
            ratio = max(0, self.hp) / self._hp_max()
            xb = self.rect.x - camara_x
            yb = self.rect.y - 8
            pygame.draw.rect(surf, (40, 0, 0), (xb, yb, ancho, 4))
            pygame.draw.rect(surf, (220, 60, 60),
                              (xb, yb, int(ancho * ratio), 4))