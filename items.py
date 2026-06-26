"""
items.py — Pickups: Quipu, Hoja de Coca, Chicha, Pututo.
Sem 3 — Bobbing senoidal de items: Δy = A·sen(ωt + φ)
"""
import math
import pygame
import config
import audio


class Item:
    def __init__(self, x, y, tipo, color, fase=0.0):
        self.tipo = tipo
        self.color = color
        self.rect = pygame.Rect(x, y, 26, 26)
        self.base_y = y
        self.fase = fase
        self.t = 0.0
        self.recogido = False

    def actualizar(self, dt):
        self.t += dt
        # Sem 3 — oscilación vertical decorativa
        self.rect.y = int(self.base_y + 6 * math.sin(2.4 * self.t + self.fase))

    def aplicar(self, jugador):
        if self.tipo == "quipu":
            jugador.quipus += 1
            audio.play("quipu")
        elif self.tipo == "coca":
            jugador.coca += 1
            jugador.boost_t = 5.0
            audio.play("coca")
        elif self.tipo == "chicha":
            jugador.curar(1)
            audio.play("coca")
        elif self.tipo == "pututo":
            jugador.pututo += 1
            audio.play("coca")
        self.recogido = True

    def dibujar(self, surf, camara_x):
        x = self.rect.x - camara_x
        y = self.rect.y
        if self.tipo == "quipu":
            # cuerda con nudos
            pygame.draw.line(surf, (210, 180, 90),
                              (x + 13, y), (x + 13, y + 26), 3)
            for i in range(3):
                pygame.draw.circle(surf, (235, 200, 90),
                                    (x + 13, y + 6 + i * 8), 4)
        elif self.tipo == "coca":
            pygame.draw.ellipse(surf, (60, 150, 80),
                                 (x, y + 4, 26, 18))
            pygame.draw.line(surf, (30, 90, 50),
                              (x, y + 13), (x + 26, y + 13), 2)
        elif self.tipo == "chicha":
            pygame.draw.rect(surf, (180, 80, 50),
                              (x + 6, y + 4, 14, 22), border_radius=4)
            pygame.draw.rect(surf, (220, 200, 100),
                              (x + 4, y, 18, 6), border_radius=2)
        elif self.tipo == "pututo":
            pygame.draw.arc(surf, (240, 220, 170),
                             (x - 4, y, 36, 28), 0.2, 3.0, 6)
            pygame.draw.circle(surf, (240, 220, 170),
                                (x + 22, y + 14), 5)
        # halo
        glow = pygame.Surface((40, 40), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*self.color, 50), (20, 20), 20)
        surf.blit(glow, (x - 7, y - 7))


def crear(x, y, tipo, fase=0.0):
    cmap = {
        "quipu": config.COLOR_QUIPU,
        "coca": (90, 200, 110),
        "chicha": (220, 120, 80),
        "pututo": (240, 220, 170),
    }
    return Item(x, y, tipo, cmap.get(tipo, (255, 255, 255)), fase)
