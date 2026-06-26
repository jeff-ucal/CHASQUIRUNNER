"""
hud.py — Heads-Up Display: vida, quipus, items, indicador de viento.
"""
import math
import pygame
import config


class HUD:
    def __init__(self):
        self.font = pygame.font.SysFont("arial", 18, bold=True)
        self.font_g = pygame.font.SysFont("arial", 28, bold=True)

    def dibujar(self, surf, jugador, nivel):
        # ----- vida (corazones) -----
        for i in range(jugador.hp_max):
            col = config.COLOR_VIDA if i < jugador.hp \
                  else config.COLOR_VIDA_FONDO
            self._dibujar_corazon(surf, 24 + i * 30, 24, col)

        # ----- quipus -----
        txt = self.font.render(
            f"Quipus  {jugador.quipus}/{nivel.quipus_necesarios}",
            True, config.COLOR_QUIPU)
        surf.blit(txt, (24, 60))

        # ----- coca y pututo -----
        txt2 = self.font.render(
            f"Coca  {jugador.coca}        Pututo  {jugador.pututo}",
            True, config.COLOR_BLANCO)
        surf.blit(txt2, (24, 86))

        # ----- nombre del nivel -----
        nm = self.font_g.render(nivel.nombre, True, config.COLOR_HUD)
        surf.blit(nm, (config.ANCHO - nm.get_width() - 24, 22))

        # ----- viento (Nivel 4) -----
        if nivel.viento != (0.0, 0.0):
            self._dibujar_viento(surf, nivel.viento)

        # ----- cooldown de la onda (tecla Q) -----
        self._dibujar_cd_onda(surf, jugador)

        # ----- estado coca / boost -----
        if jugador.boost_t > 0:
            barra = int(180 * (jugador.boost_t / 5.0))
            pygame.draw.rect(surf, (60, 30, 80),
                              (24, 116, 180, 8))
            pygame.draw.rect(surf, (90, 200, 110),
                              (24, 116, barra, 8))
            t = self.font.render("Hoja de coca activa", True,
                                  (180, 240, 200))
            surf.blit(t, (24, 124))

    def _dibujar_corazon(self, surf, x, y, color):
        pygame.draw.circle(surf, color, (x + 6, y + 8), 7)
        pygame.draw.circle(surf, color, (x + 18, y + 8), 7)
        pygame.draw.polygon(surf, color,
                             [(x, y + 10), (x + 24, y + 10), (x + 12, y + 26)])

    def _dibujar_cd_onda(self, surf, jugador):
        x, y, r = 200, 38, 22
        # base del icono
        listo = jugador.cd_onda <= 0
        col_base = (245, 220, 130) if listo else (90, 90, 100)
        pygame.draw.circle(surf, col_base, (x, y), r)
        pygame.draw.circle(surf, (40, 30, 20), (x, y), r, 2)
        # anillo interno representando "onda"
        pygame.draw.circle(surf, (255, 255, 240), (x, y), r - 6, 2)
        # arco de cooldown (decrece en sentido horario)
        if not listo:
            ratio = jugador.cd_onda / config.WAYRA_ONDA_CD
            ang_fin = -math.pi / 2
            ang_ini = ang_fin + 2 * math.pi * ratio
            pygame.draw.arc(surf, (20, 20, 20),
                             (x - r, y - r, r * 2, r * 2),
                             ang_fin, ang_ini, r)
        # tecla
        f = pygame.font.SysFont("arial", 12, bold=True)
        t = f.render("Q", True, (20, 20, 20))
        surf.blit(t, (x - 4, y - 8))
        # pututos extras (cargas)
        if jugador.pututo > 0:
            f2 = pygame.font.SysFont("arial", 14, bold=True)
            t2 = f2.render(f"+{jugador.pututo}", True, (255, 230, 130))
            surf.blit(t2, (x + r + 4, y - 8))

    def _dibujar_viento(self, surf, viento):
        vx, vy = viento
        ang = math.atan2(vy, vx)
        x0, y0 = config.ANCHO - 140, 60
        pygame.draw.rect(surf, (15, 25, 40), (x0 - 4, y0 - 4, 120, 38))
        t = pygame.font.SysFont("arial", 14, bold=True).render(
            "VIENTO", True, config.COLOR_VIENTO)
        surf.blit(t, (x0, y0 - 18))
        ex = x0 + 60 + int(40 * math.cos(ang))
        ey = y0 + 18 + int(40 * math.sin(ang))
        pygame.draw.line(surf, config.COLOR_VIENTO,
                          (x0 + 60, y0 + 18), (ex, ey), 3)
        pygame.draw.circle(surf, config.COLOR_VIENTO, (ex, ey), 4)
