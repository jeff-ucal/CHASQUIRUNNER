
import math
import pygame
import config
import assets
from physics import vector_desde_angulo
from projectiles import Flecha, disparar_radial


class RumiNahui: # Jefe final del juego. Tres fases con ataques distintos, que se van alternando según su vida. Sem 14-15.
    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, 130, 160) # tamaño del sprite
        self.hp_max = 20
        self.hp = self.hp_max
        self.viva = True
        self.stun_t = 0.0
        self.tipo = "boss"
        self.sprite = assets.cargar_sprite("rumi", (130, 160),
                                            color_fb=(120, 60, 110))
        # tiempos
        self.fase = 1
        self.t = 0.0
        self.ataque_t = 0.0
        # Sem 15 — telegraph
        self.telegraph_t = 0.0
        self.telegraph_dir = (1, 0)
        # parámetros espiral (Sem 14)
        self.theta_espiral = 0.0
        self.spiral_a = 6.0
        self.dano_contacto = 1
        # cooldown radial
        self.cd_radial = 2.5
        self.cd_combo = 1.6

    def rect_hit(self): # Devuelve el rectángulo para detectar colisiones con el jugador. Puede ser distinto al rect del sprite para facilitar el juego.
        return self.rect

    def recibir_dano(self, n=1, stun=False): # El jefe recibe daño. Si stun=True, se aturde (salta la animación de recibir daño y no ataca durante un momento). Si la vida llega a 0, muere.
        self.hp -= n
        if self.hp <= self.hp_max * 0.6 and self.fase == 1:
            self.fase = 2
        if self.hp <= self.hp_max * 0.3 and self.fase == 2:
            self.fase = 3
        if self.hp <= 0:
            self.viva = False

    # ----------------------------------------------------------
    def actualizar(self, dt, jugador, solidos, lista_proyectiles, ancho_mundo): # Actualiza el estado del jefe cada frame. dt es el tiempo en segundos desde la última actualización. jugador es el objeto del jugador (para apuntar ataques). solidos es la lista de objetos sólidos (para no atravesarlos con ataques). lista_proyectiles es la lista donde se deben agregar los proyectiles que el jefe dispare. ancho_mundo es el ancho total del nivel (para limitar ataques).   
        self.t += dt
        self.ataque_t -= dt
        if self.telegraph_t > 0:
            self.telegraph_t -= dt

        cx, cy = self.rect.center
        if self.fase == 1:
            # FASE 1 — RADIAL cada cd_radial s con telegraph 0.6 s antes
            if self.ataque_t <= 0 and self.telegraph_t <= 0:
                self.telegraph_t = 0.6
            if self.telegraph_t > 0 and self.telegraph_t - dt <= 0:
                proyectiles = disparar_radial(Flecha, cx, cy, n=14)
                for p in proyectiles:
                    p.color = (255, 90, 90)
                lista_proyectiles.extend(proyectiles)
                self.ataque_t = self.cd_radial

        elif self.fase == 2:
            # FASE 2 — ESPIRAL r(θ)=aθ. Lanza un proyectil por step
            if self.ataque_t <= 0:
                self.theta_espiral += math.radians(28)
                # velocidad inicial paralela a la tangente del espiral
                # Aquí simplificado: usar el ángulo theta como dirección
                vx, vy = vector_desde_angulo(self.theta_espiral, 360)
                p = Flecha(cx, cy, theta=self.theta_espiral, velocidad=380)
                p.color = (255, 160, 80)
                lista_proyectiles.append(p)
                self.ataque_t = 0.06

        elif self.fase == 3:
            # FASE 3 — COMBO: radial cada cd_combo + espiral continuo
            self.theta_espiral += math.radians(40)
            if self.ataque_t <= 0 and self.telegraph_t <= 0:
                self.telegraph_t = 0.45
            if self.telegraph_t > 0 and self.telegraph_t - dt <= 0:
                proyectiles = disparar_radial(Flecha, cx, cy, n=10)
                for p in proyectiles:
                    p.color = (255, 80, 80)
                lista_proyectiles.extend(proyectiles)
                self.ataque_t = self.cd_combo
            # espiral por encima
            if int(self.t * 20) % 2 == 0:
                p = Flecha(cx, cy, theta=self.theta_espiral, velocidad=440)
                p.color = (255, 200, 120)
                lista_proyectiles.append(p)

    # ----------------------------------------------------------
    def dibujar(self, surf, camara_x): # Dibuja el jefe en la pantalla. camara_x es el desplazamiento horizontal de la cámara (para dibujar en la posición correcta).
        x = self.rect.x - camara_x
        # halo por fase
        halo_color = {1: (180, 60, 60), 2: (200, 130, 60),
                      3: (255, 70, 70)}.get(self.fase, (200, 80, 80))
        halo = pygame.Surface((self.rect.w + 24, self.rect.h + 24),
                               pygame.SRCALPHA)
        pygame.draw.ellipse(halo, (*halo_color, 60), halo.get_rect())
        surf.blit(halo, (x - 12, self.rect.y - 12))
        surf.blit(self.sprite, (x, self.rect.y))

        #  anillo rojo creciente antes del ataque
        if self.telegraph_t > 0:
            alpha = max(0, min(255, int(255 * (1 - self.telegraph_t / 0.6))))
            r = int(40 + (1 - self.telegraph_t / 0.6) * 240)
            tele = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(tele, (*config.COLOR_TELEGRAPH, alpha),
                               (r, r), r, 4)
            surf.blit(tele, (self.rect.centerx - camara_x - r,
                             self.rect.centery - r))

        # barra de jefe
        ancho = 540
        x0 = (config.ANCHO - ancho) // 2
        y0 = 22
        pygame.draw.rect(surf, (40, 0, 0), (x0, y0, ancho, 18))
        ratio = max(0, self.hp) / self.hp_max
        pygame.draw.rect(surf, (220, 50, 50),
                          (x0, y0, int(ancho * ratio), 18))
        pygame.draw.rect(surf, config.COLOR_BLANCO, (x0, y0, ancho, 18), 2)
        f = pygame.font.SysFont("arial", 16, bold=True)
        t = f.render(f"RUMI ÑAHUI — Fase {self.fase}", True,
                     config.COLOR_BLANCO)
        surf.blit(t, (x0 + 10, y0 - 22))
