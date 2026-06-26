
import math
import pygame
import config
import assets
from physics import oscilacion
from enemies import GuerreroRebelde, Vigia, Puma, Condor
from boss import RumiNahui
from projectiles import Flecha
import items as items_mod


# ============================================================
class Plataforma:
    def __init__(self, x, y, w, h, color=None, tipo="suelo"):
        self.rect = pygame.Rect(x, y, w, h)
        self.color = color or config.COLOR_PISO
        self.tipo = tipo  # "suelo", "muro_inca", "hielo"

    def dibujar(self, surf, camara_x):
        r = self.rect.copy()
        r.x -= camara_x
        if self.tipo == "muro_inca":
            pygame.draw.rect(surf, config.COLOR_MURO_INCA, r)
            # estética bloques
            for j in range(0, r.height, 24):
                for i in range(0, r.width, 32):
                    pygame.draw.rect(surf, (90, 80, 75),
                                      (r.x + i, r.y + j, 32, 24), 1)
        else:
            pygame.draw.rect(surf, self.color, r, border_radius=4)
            pygame.draw.rect(surf, (20, 20, 20), r, 2, border_radius=4)


# ============================================================
class PuenteOscilante:
    """Sem 3 — Δx = A·sen(ωt + φ). El jugador, al estar encima, hereda Δx."""
    def __init__(self, x_base, y, w, h, amplitud, omega, fase=0.0):
        self.base = pygame.Rect(x_base, y, w, h)
        self.rect = pygame.Rect(x_base, y, w, h)
        self.A = amplitud
        self.omega = omega
        self.fase = fase
        self.t = 0.0
        self.dx = 0.0

    def actualizar(self, dt):
        self.t += dt
        nuevo_dx = oscilacion(self.t, self.A, self.omega, self.fase)
        self.delta = nuevo_dx - self.dx
        self.dx = nuevo_dx
        self.rect.x = int(self.base.x + self.dx)

    def dibujar(self, surf, camara_x):
        r = self.rect.copy()
        r.x -= camara_x
        pygame.draw.rect(surf, config.COLOR_PUENTE, r, border_radius=4)
        # tablas
        for i in range(0, r.width, 28):
            pygame.draw.line(surf, (80, 50, 30),
                              (r.x + i, r.y), (r.x + i, r.y + r.height), 1)


# ============================================================
class Pendulo:
    """Sem 13 — Péndulo simple parametrizado en t.
       θ(t) = θ_max·cos(ωt) ; ω = √(g/L)
       Posición = pivote + L·(sen θ, cos θ)
    """
    def __init__(self, pivote, L, theta_max=math.radians(50), masa=18):
        self.pivote = pivote
        self.L = L
        self.theta_max = theta_max
        self.omega = math.sqrt(config.G / max(60, L))  # con L grande, lento
        self.t = 0.0
        self.masa = masa

    def actualizar(self, dt):
        self.t += dt

    def posicion(self):
        theta = self.theta_max * math.cos(self.omega * self.t)
        x = self.pivote[0] + self.L * math.sin(theta)
        y = self.pivote[1] + self.L * math.cos(theta)
        return (int(x), int(y), theta)

    def rect(self):
        x, y, _ = self.posicion()
        return pygame.Rect(x - self.masa, y - self.masa,
                           self.masa * 2, self.masa * 2)

    def dibujar(self, surf, camara_x):
        x, y, _ = self.posicion()
        x -= camara_x
        px = self.pivote[0] - camara_x
        pygame.draw.line(surf, (60, 50, 40), (px, self.pivote[1]),
                          (x, y), 3)
        pygame.draw.circle(surf, (40, 40, 40), (x, y), self.masa)
        pygame.draw.circle(surf, (90, 90, 90), (x, y), self.masa, 2)


# ============================================================
class Torreta:
    """Sem 13 — dispara flecha cada T segundos en dirección θ fija.
    Sem 15 — telegraph rojo 0.4 s antes."""
    def __init__(self, x, y, theta, T=2.0):
        self.pos = (x, y)
        self.theta = theta
        self.T = T
        self.cd = T
        self.tele = 0.0

    def actualizar(self, dt, lista_proyectiles):
        self.cd -= dt
        if self.cd <= 0.4 and self.tele <= 0:
            self.tele = 0.4
        if self.tele > 0:
            self.tele -= dt
        if self.cd <= 0:
            f = Flecha(self.pos[0], self.pos[1], theta=self.theta, velocidad=540)
            f.color = (255, 200, 100)
            lista_proyectiles.append(f)
            self.cd = self.T

    def dibujar(self, surf, camara_x):
        x = self.pos[0] - camara_x
        y = self.pos[1]
        pygame.draw.rect(surf, (90, 80, 70), (x - 14, y - 14, 28, 28))
        # cañón
        ex = x + int(28 * math.cos(self.theta))
        ey = y + int(28 * math.sin(self.theta))
        pygame.draw.line(surf, (40, 30, 20), (x, y), (ex, ey), 6)
        if self.tele > 0:
            # línea roja telegraph (Sem 15)
            tx = x + int(900 * math.cos(self.theta))
            ty = y + int(900 * math.sin(self.theta))
            tele_surf = pygame.Surface((config.ANCHO, config.ALTO),
                                        pygame.SRCALPHA)
            pygame.draw.line(tele_surf,
                              (*config.COLOR_TELEGRAPH, 140),
                              (x, y), (tx, ty), 3)
            surf.blit(tele_surf, (0, 0))


# ============================================================
class Nivel:
    fondo = "valle"
    nombre = "Nivel"
    ancho = config.ANCHO * 2
    spawn = (60, 400)
    quipus_necesarios = 3
    suelo_hielo = False
    viento = (0.0, 0.0)

    def __init__(self):
        self.plataformas = []
        self.enemigos = []
        self.items = []
        self.puentes = []
        self.pendulos = []
        self.torretas = []
        self.boss = None
        self.proyectiles = []
        self.fondo_surf = assets.cargar_fondo(self.fondo)
        self.meta_x = self.ancho - 120
        self.completado = False
        self.t = 0.0
        self._construir()

    def _construir(self):
        raise NotImplementedError

    # ----------------------------------------------------------
    def todos_los_solidos(self):
        out = [p.rect for p in self.plataformas]
        out += [pu.rect for pu in self.puentes]
        return out

    def muros_inca(self):
        return [p.rect for p in self.plataformas if p.tipo == "muro_inca"]

    # ----------------------------------------------------------
    def actualizar(self, dt, jugador):
        self.t += dt
        # heredar viento
        jugador.viento = self.viento
        jugador.en_hielo = self.suelo_hielo

        for puente in self.puentes:
            puente.actualizar(dt)
        for pendulo in self.pendulos:
            pendulo.actualizar(dt)
        for tor in self.torretas:
            tor.actualizar(dt, self.proyectiles)

        # daño por péndulo
        for pendulo in self.pendulos:
            if pendulo.rect().colliderect(jugador.rect):
                jugador.recibir_dano(1)

        for e in self.enemigos:
            if not e.viva:
                continue
            e.actualizar(dt, jugador, self.todos_los_solidos(),
                         self.proyectiles, self.ancho)
            if e.rect_hit().colliderect(jugador.rect):
                jugador.recibir_dano(e.dano_contacto)
        if self.boss and self.boss.viva:
            self.boss.actualizar(dt, jugador, self.todos_los_solidos(),
                                  self.proyectiles, self.ancho)
            if self.boss.rect_hit().colliderect(jugador.rect):
                jugador.recibir_dano(self.boss.dano_contacto)

        # puente arrastra al jugador (jugador hereda Δx)
        for puente in self.puentes:
            if jugador.rect.bottom == puente.rect.top \
                    or (jugador.rect.colliderect(puente.rect.inflate(0, 4))
                        and jugador.en_piso):
                jugador.rect.x += int(puente.delta)

        # items
        for it in self.items:
            it.actualizar(dt)
            if not it.recogido and it.rect.colliderect(jugador.rect):
                it.aplicar(jugador)
        self.items = [it for it in self.items if not it.recogido]
        self.enemigos = [e for e in self.enemigos if e.viva]

        # condición de victoria del nivel
        if self.boss is not None:
            if not self.boss.viva:
                self.completado = True
        else:
            if jugador.quipus >= self.quipus_necesarios \
                    and jugador.rect.x >= self.meta_x:
                self.completado = True

    # ----------------------------------------------------------
    def dibujar(self, surf, camara_x):
        # fondo paralax: se repite si el nivel es más ancho que la pantalla
        repeticiones = max(1, self.ancho // config.ANCHO + 1)
        for i in range(repeticiones):
            x = i * config.ANCHO - int(camara_x * 0.4) % config.ANCHO
            surf.blit(self.fondo_surf, (x - config.ANCHO, 0))
            surf.blit(self.fondo_surf, (x, 0))
        for p in self.plataformas:
            p.dibujar(surf, camara_x)
        for puente in self.puentes:
            puente.dibujar(surf, camara_x)
        for pendulo in self.pendulos:
            pendulo.dibujar(surf, camara_x)
        for tor in self.torretas:
            tor.dibujar(surf, camara_x)
        for it in self.items:
            it.dibujar(surf, camara_x)
        for e in self.enemigos:
            e.dibujar(surf, camara_x)
        if self.boss and self.boss.viva:
            self.boss.dibujar(surf, camara_x)
        for p in self.proyectiles:
            p.dibujar(surf, camara_x)
        # meta visual
        if self.boss is None:
            mx = self.meta_x - camara_x
            pygame.draw.polygon(surf, (240, 200, 80),
                                 [(mx, 200), (mx + 40, 240),
                                  (mx, 280)])
            pygame.draw.line(surf, (140, 90, 40),
                              (mx, 200), (mx, config.ALTO - 80), 4)


# ============================================================
class Nivel1Valle(Nivel):
    fondo = "valle"
    nombre = "1. Valle Sagrado"
    ancho = 2400
    spawn = (60, 500)
    quipus_necesarios = 3

    def _construir(self):
        # piso largo
        self.plataformas.append(
            Plataforma(0, config.PISO_Y, self.ancho, 90, (110, 76, 40)))
        # plataformas de salto
        for x in [320, 720, 1080, 1480, 1860]:
            self.plataformas.append(
                Plataforma(x, config.PISO_Y - 140, 140, 24,
                            (140, 100, 50)))
        # enemigos
        self.enemigos.append(GuerreroRebelde(420, config.PISO_Y - 88,
                                              ax=320, bx=560))
        self.enemigos.append(GuerreroRebelde(900, config.PISO_Y - 88,
                                              ax=820, bx=1080,
                                              con_arco=True))
        self.enemigos.append(GuerreroRebelde(1500, config.PISO_Y - 88,
                                              ax=1400, bx=1700))
        # items
        self.items.append(items_mod.crear(360, config.PISO_Y - 200, "quipu"))
        self.items.append(items_mod.crear(1100, config.PISO_Y - 200, "quipu"))
        self.items.append(items_mod.crear(1860, config.PISO_Y - 200, "quipu"))
        self.items.append(items_mod.crear(820, config.PISO_Y - 50, "coca"))
        self.items.append(items_mod.crear(1700, config.PISO_Y - 50, "chicha"))


# ============================================================
class Nivel2Apurimac(Nivel):
    fondo = "apurimac"
    nombre = "2. Cañón del Apurímac"
    ancho = 2600
    spawn = (40, 460)
    quipus_necesarios = 2

    def _construir(self):
        # plataformas iniciales y finales sólidas
        self.plataformas.append(
            Plataforma(0, config.PISO_Y, 380, 90, (90, 70, 50)))
        self.plataformas.append(
            Plataforma(self.ancho - 380, config.PISO_Y, 380, 90,
                        (90, 70, 50)))
        # plataformas elevadas para arqueros
        self.plataformas.append(Plataforma(800, 360, 160, 20))
        self.plataformas.append(Plataforma(1400, 320, 160, 20))
        self.plataformas.append(Plataforma(2000, 380, 160, 20))
        # 3 puentes oscilantes con distintas fases
        self.puentes.append(PuenteOscilante(
            420, config.PISO_Y, 320, 24, amplitud=40, omega=2.0, fase=0.0))
        self.puentes.append(PuenteOscilante(
            1000, config.PISO_Y, 320, 24, amplitud=55, omega=2.4,
            fase=math.pi / 2))
        self.puentes.append(PuenteOscilante(
            1620, config.PISO_Y, 320, 24, amplitud=70, omega=2.8,
            fase=math.pi))
        # arqueros en plataformas
        self.enemigos.append(GuerreroRebelde(820, 360 - 88,
                                              ax=800, bx=940,
                                              con_arco=True))
        self.enemigos.append(GuerreroRebelde(1420, 320 - 88,
                                              ax=1400, bx=1540,
                                              con_arco=True))
        self.enemigos.append(GuerreroRebelde(2020, 380 - 88,
                                              ax=2000, bx=2140,
                                              con_arco=True))
        # vigía al final
        self.enemigos.append(Vigia(self.ancho - 200, config.PISO_Y - 84,
                                    mira_derecha=False))
        # items
        self.items.append(items_mod.crear(700, 320, "quipu"))
        self.items.append(items_mod.crear(1300, 280, "quipu"))
        self.items.append(items_mod.crear(2200, 340, "chicha"))


# ============================================================
class Nivel3Selva(Nivel):
    fondo = "selva"
    nombre = "3. Ceja de Selva"
    ancho = 2600
    spawn = (40, 480)
    quipus_necesarios = 3

    def _construir(self):
        self.plataformas.append(
            Plataforma(0, config.PISO_Y, self.ancho, 90, (60, 90, 50)))
        # plataformas de copa de árboles
        for x in [440, 880, 1280, 1700, 2120]:
            self.plataformas.append(
                Plataforma(x, config.PISO_Y - 180, 130, 18,
                            (70, 120, 60)))
        # péndulos colgando (lianas con piedra peligrosa)
        self.pendulos.append(Pendulo((600, 100), L=300))
        self.pendulos.append(Pendulo((1100, 100), L=240))
        self.pendulos.append(Pendulo((1500, 100), L=320))
        self.pendulos.append(Pendulo((1900, 100), L=260))
        # pumas (Sem 11)
        self.enemigos.append(Puma(700, config.PISO_Y - 56))
        self.enemigos.append(Puma(1500, config.PISO_Y - 56))
        self.enemigos.append(Puma(2200, config.PISO_Y - 56))
        # un guerrero
        self.enemigos.append(GuerreroRebelde(1200, config.PISO_Y - 88,
                                              ax=1100, bx=1380))
        # items
        self.items.append(items_mod.crear(480, config.PISO_Y - 230, "quipu"))
        self.items.append(items_mod.crear(1300, config.PISO_Y - 230, "quipu"))
        self.items.append(items_mod.crear(2160, config.PISO_Y - 230, "quipu"))
        self.items.append(items_mod.crear(900, config.PISO_Y - 50, "coca"))
        self.items.append(items_mod.crear(1700, config.PISO_Y - 50, "pututo"))


# ============================================================
class Nivel4Altiplano(Nivel):
    fondo = "altiplano"
    nombre = "4. Altiplano / Puna"
    ancho = 2800
    spawn = (40, 480)
    quipus_necesarios = 3
    suelo_hielo = True
    viento = (-90.0, 0.0)

    def _construir(self):
        self.plataformas.append(
            Plataforma(0, config.PISO_Y, self.ancho, 90,
                        (210, 220, 230), tipo="hielo"))
        for x in [500, 900, 1300, 1700, 2100, 2500]:
            self.plataformas.append(
                Plataforma(x, config.PISO_Y - 130, 150, 22,
                            (220, 230, 240), tipo="hielo"))
        # 3 cóndores con fases, radios, offsets y cd_inicial distintos.
        # Esto garantiza que ocupen ZONAS DIFERENTES alrededor de Wayra
        # y no ataquen sincronizados.
        self.enemigos.append(Condor(600, 200, fase=0.0,
                                     radio=170, cd_inicial=3.5,
                                     offset_seguimiento=(-380, -220)))
        self.enemigos.append(Condor(1300, 240, fase=2 * math.pi / 3,
                                     radio=200, cd_inicial=5.0,
                                     offset_seguimiento=(0, -260)))
        self.enemigos.append(Condor(2200, 220, fase=4 * math.pi / 3,
                                     radio=230, cd_inicial=6.8,
                                     offset_seguimiento=(380, -220)))
        # 2 pumas en el altiplano (Sem 11 — homing)
        self.enemigos.append(Puma(900, config.PISO_Y - 56))
        self.enemigos.append(Puma(1900, config.PISO_Y - 56))
        # guerrero arquero al final (Sem 7 — spread)
        self.enemigos.append(GuerreroRebelde(2500, config.PISO_Y - 88,
                                              ax=2480, bx=2640,
                                              con_arco=True))
        # items: 3 quipus + extras
        self.items.append(items_mod.crear(540, config.PISO_Y - 180, "quipu"))
        self.items.append(items_mod.crear(1400, config.PISO_Y - 180, "quipu"))
        self.items.append(items_mod.crear(2400, config.PISO_Y - 180, "quipu"))
        self.items.append(items_mod.crear(2150, config.PISO_Y - 50, "chicha"))
        self.items.append(items_mod.crear(1100, config.PISO_Y - 50, "coca"))
        self.items.append(items_mod.crear(800, config.PISO_Y - 180, "pututo"))


# ============================================================
class Nivel5Ingapirca(Nivel):
    fondo = "ingapirca"
    nombre = "5. Fortaleza de Ingapirca"
    ancho = config.ANCHO   # arena cerrada
    spawn = (120, 480)
    quipus_necesarios = 0

    def _construir(self):
        # piso
        self.plataformas.append(
            Plataforma(0, config.PISO_Y, self.ancho, 90,
                        (110, 100, 95)))
        # MUROS INCAS — la honda rebota aquí (Sem 9)
        self.plataformas.append(
            Plataforma(0, 0, 30, config.ALTO, tipo="muro_inca"))
        self.plataformas.append(
            Plataforma(self.ancho - 30, 0, 30, config.ALTO,
                        tipo="muro_inca"))
        # cobertura central inca
        self.plataformas.append(
            Plataforma(580, config.PISO_Y - 110, 120, 110,
                        tipo="muro_inca"))
        self.plataformas.append(
            Plataforma(330, 360, 90, 90, tipo="muro_inca"))
        self.plataformas.append(
            Plataforma(860, 360, 90, 90, tipo="muro_inca"))
        # torretas en las esquinas (Sem 13)
        self.torretas.append(Torreta(60, 120, theta=math.radians(35), T=2.5))
        self.torretas.append(Torreta(self.ancho - 60, 120,
                                      theta=math.radians(180 - 35), T=2.5))
        # péndulos pesados (trampas Sem 13)
        self.pendulos.append(Pendulo((220, 60), L=200,
                                      theta_max=math.radians(45)))
        self.pendulos.append(Pendulo((self.ancho - 220, 60), L=220,
                                      theta_max=math.radians(45)))
        # boss centrado
        self.boss = RumiNahui(self.ancho // 2 - 65, 240)
