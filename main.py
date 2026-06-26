"""
main.py — Punto de entrada de Chasqui Runner: Mensajero del Imperio.
Proyecto Final — Cálculo Trigonométrico (UCAL 2026-1)

Estados: Menu → Jugar → Pausa → GameOver → Victoria
Cada estado tiene su propio handle de eventos y render.
"""
import math
import sys
import pygame

import config
import assets
import audio
import video
from player import Wayra
from hud import HUD
from physics import angulo_entre, distancia, normalizar
from projectiles import Honda, Boleadora, Laser
from levels import (Nivel1Valle, Nivel2Apurimac, Nivel3Selva,
                     Nivel4Altiplano, Nivel5Ingapirca)


# Música asociada a cada índice de nivel (0..4)
MUSICA_NIVEL = ["valle", "apurimac", "selva", "altiplano", "ingapirca"]


# ============================================================
class Juego:
    def __init__(self):
        pygame.init()
        audio.inicializar()
        pygame.display.set_caption(config.TITULO)
        self.pantalla = pygame.display.set_mode((config.ANCHO, config.ALTO))
        self.clock = pygame.time.Clock()
        self.estado = config.ESTADO_MENU
        self.font = pygame.font.SysFont("arial", 22, bold=True)
        self.font_g = pygame.font.SysFont("arial", 56, bold=True)
        self.font_m = pygame.font.SysFont("arial", 30, bold=True)
        assets.todas()
        audio.precargar_todo()
        self.hud = HUD()
        self.jugador = None
        self.nivel = None
        self.indice_nivel = 0
        self.niveles_clases = [Nivel1Valle, Nivel2Apurimac, Nivel3Selva,
                                Nivel4Altiplano, Nivel5Ingapirca]
        self.camara_x = 0
        self.transicion_t = 0.0
        self.mensaje_transicion = ""
        # Trailer: lo reproducimos sólo la primera vez (no en reintentos)
        self.trailer_visto = False
        # selector de nivel
        self.seleccion_idx = 0
        self._nivel_descripciones = [
            ("Valle Sagrado", "Tutorial. Aprende a moverte, saltar y\nusar la honda."),
            ("Cañón Apurímac", "Puentes oscilantes con A·sen(ωt+φ).\nArqueros en plataformas."),
            ("Ceja de Selva", "Pumas con homing.\nPéndulos pesados cuelgan del techo."),
            ("Altiplano / Puna", "Viento que desvía proyectiles.\nSuelo helado. Pumas + cóndores."),
            ("Ingapirca", "Boss Rumi Ñahui en 3 fases:\nradial, espiral y combo."),
        ]

    def reproducir_trailer_si_corresponde(self):
        if self.trailer_visto:
            return
        self.trailer_visto = True
        if not video.hay_trailer():
            return
        if not video.hay_soporte_video():
            video.render_aviso_sin_opencv(self.pantalla)
            return
        video.reproducir_trailer(self.pantalla, self.clock, True)

    # ----------------------------------------------------------
    def reiniciar(self):
        self._iniciar_desde_nivel(0)

    def _iniciar_desde_nivel(self, idx):
        idx = max(0, min(idx, len(self.niveles_clases) - 1))
        self.indice_nivel = idx
        self._cargar_nivel(idx)
        self.jugador = Wayra(*self.nivel.spawn)
        self.estado = config.ESTADO_JUGAR
        audio.musica(MUSICA_NIVEL[idx])

    def _cargar_nivel(self, idx):
        self.nivel = self.niveles_clases[idx]()
        if self.jugador:
            self.jugador.rect.topleft = self.nivel.spawn
            self.jugador.vx = self.jugador.vy = 0
            self.jugador.quipus = 0
        audio.musica(MUSICA_NIVEL[idx])

    def _siguiente_nivel(self):
        self.indice_nivel += 1
        if self.indice_nivel >= len(self.niveles_clases):
            self.estado = config.ESTADO_VICTORIA
            audio.musica("victoria")
            audio.play("victoria")
            return
        self._cargar_nivel(self.indice_nivel)
        self.transicion_t = 1.6
        self.mensaje_transicion = self.nivel.nombre
        self.estado = config.ESTADO_TRANSICION

    # ==========================================================
    # LOOP
    # ==========================================================
    def run(self):
        # Reproducir trailer la PRIMERA vez antes del menú
        self.reproducir_trailer_si_corresponde()
        audio.musica("menu")
        while True:
            dt = self.clock.tick(config.FPS) / 1000.0
            self._eventos()
            if self.estado == config.ESTADO_JUGAR:
                self._update_juego(dt)
                self._render_juego()
            elif self.estado == config.ESTADO_TRANSICION:
                self.transicion_t -= dt
                self._render_juego()
                self._render_transicion()
                if self.transicion_t <= 0:
                    self.estado = config.ESTADO_JUGAR
            elif self.estado == config.ESTADO_PAUSA:
                self._render_juego()
                self._render_overlay("PAUSA",
                    "ESC: continuar    R: reiniciar nivel    M: menú")
            elif self.estado == config.ESTADO_GAME_OVER:
                self._render_juego()
                self._render_overlay("GAME OVER",
                    "R: reintentar    M: menú")
            elif self.estado == config.ESTADO_VICTORIA:
                self._render_victoria()
            elif self.estado == config.ESTADO_SELECCION:
                self._render_seleccion()
            else:  # MENU
                self._render_menu()
            pygame.display.flip()

    # ==========================================================
    # EVENTOS
    # ==========================================================
    def _eventos(self):
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE:
                    if self.estado == config.ESTADO_JUGAR:
                        self.estado = config.ESTADO_PAUSA
                    elif self.estado == config.ESTADO_PAUSA:
                        self.estado = config.ESTADO_JUGAR
                if ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                    if self.estado == config.ESTADO_MENU:
                        # ENTER en el menú abre el selector de nivel
                        self.estado = config.ESTADO_SELECCION
                    elif self.estado == config.ESTADO_SELECCION:
                        self._iniciar_desde_nivel(self.seleccion_idx)
                if self.estado == config.ESTADO_SELECCION:
                    if ev.key in (pygame.K_LEFT, pygame.K_a):
                        self.seleccion_idx = max(0, self.seleccion_idx - 1)
                    elif ev.key in (pygame.K_RIGHT, pygame.K_d):
                        self.seleccion_idx = min(
                            len(self.niveles_clases) - 1,
                            self.seleccion_idx + 1)
                    elif ev.key == pygame.K_ESCAPE:
                        self.estado = config.ESTADO_MENU
                    # acceso directo con números 1-5
                    for n, k in enumerate(
                            (pygame.K_1, pygame.K_2, pygame.K_3,
                             pygame.K_4, pygame.K_5)):
                        if ev.key == k:
                            self._iniciar_desde_nivel(n)
                # acceso directo 1-5 desde el menú principal
                if self.estado == config.ESTADO_MENU:
                    for n, k in enumerate(
                            (pygame.K_1, pygame.K_2, pygame.K_3,
                             pygame.K_4, pygame.K_5)):
                        if ev.key == k:
                            self._iniciar_desde_nivel(n)
                if ev.key == pygame.K_r:
                    if self.estado in (config.ESTADO_GAME_OVER,
                                        config.ESTADO_PAUSA):
                        self.reiniciar()
                if ev.key == pygame.K_m:
                    if self.estado in (config.ESTADO_PAUSA,
                                        config.ESTADO_GAME_OVER):
                        self.estado = config.ESTADO_MENU
                # gameplay
                if self.estado == config.ESTADO_JUGAR:
                    if ev.key == pygame.K_1:
                        self._disparar_honda()
                    if ev.key == pygame.K_2:
                        self._disparar_boleadora()
                    if ev.key == pygame.K_e:
                        self._disparar_laser()
                    if ev.key == pygame.K_LSHIFT or ev.key == pygame.K_RSHIFT:
                        if self.jugador.coca > 0 \
                                and self.jugador.boost_t <= 0:
                            self.jugador.coca -= 1
                            self.jugador.boost_t = 5.0
                    if ev.key == pygame.K_q:
                        self._usar_pututo()
            if ev.type == pygame.MOUSEBUTTONDOWN \
                    and self.estado == config.ESTADO_JUGAR:
                if ev.button == 1:
                    self._disparar_honda()
                elif ev.button == 3:
                    self._disparar_boleadora()
            if ev.type == pygame.MOUSEBUTTONDOWN \
                    and self.estado == config.ESTADO_SELECCION:
                idx = self._tarjeta_bajo_mouse(ev.pos)
                if idx is not None:
                    if idx == self.seleccion_idx:
                        self._iniciar_desde_nivel(idx)
                    else:
                        self.seleccion_idx = idx
            if ev.type == pygame.MOUSEMOTION \
                    and self.estado == config.ESTADO_SELECCION:
                idx = self._tarjeta_bajo_mouse(ev.pos)
                if idx is not None:
                    self.seleccion_idx = idx

    # ----------------------------------------------------------
    def _disparar_honda(self):
        if self.jugador.cd_honda > 0:
            return
        cx, cy = self.jugador.rect.center
        h = Honda(cx, cy, self.jugador.angulo_apuntado,
                   viento=self.jugador.viento)
        self.nivel.proyectiles.append(h)
        self.jugador.cd_honda = 0.22   # antes 0.40
        self.jugador.marcar_disparo()
        audio.play("honda")

    def _disparar_boleadora(self):
        if self.jugador.cd_boleadora > 0:
            return
        cx, cy = self.jugador.rect.center
        b = Boleadora(cx, cy, self.jugador.angulo_apuntado,
                       viento=self.jugador.viento)
        self.nivel.proyectiles.append(b)
        self.jugador.cd_boleadora = 0.32  # antes 0.55
        self.jugador.marcar_disparo()
        audio.play("boleadora")

    def _disparar_laser(self):
        if self.jugador.cd_laser > 0:
            return
        cx, cy = self.jugador.rect.center
        l = Laser(cx, cy, self.jugador.angulo_apuntado,
                   viento=self.jugador.viento)
        self.nivel.proyectiles.append(l)
        self.jugador.cd_laser = config.LASER_CD
        self.jugador.marcar_disparo()
        audio.play("honda", 0.8)  # reutilizamos sonido existente

    def _usar_pututo(self):
        """Onda expansiva. Si el cooldown está listo, lanza directamente.
        Si está en cooldown pero hay pututos en inventario, los gasta para
        resetear el cooldown."""
        if self.jugador.cd_onda > 0:
            if self.jugador.pututo <= 0:
                return
            self.jugador.pututo -= 1
            self.jugador.cd_onda = 0  # consume pututo para resetear cd
        if not self.jugador.lanzar_onda():
            return
        audio.play("onda")
        # aplicar empuje radial a enemigos en rango
        radio = config.WAYRA_ONDA_RADIO
        cx, cy = self.jugador.rect.center
        objetivos = list(self.nivel.enemigos)
        if self.nivel.boss:
            objetivos.append(self.nivel.boss)
        for e in objetivos:
            d = distancia((cx, cy), e.rect.center)
            if d < radio:
                ux, uy = normalizar(e.rect.centerx - cx,
                                     e.rect.centery - cy)
                fuerza = 280 * (1 - d / radio)
                e.rect.x += int(ux * fuerza)
                e.rect.y += int(uy * fuerza)
                e.recibir_dano(1, stun=True)
        # también destruye proyectiles enemigos cercanos
        for p in self.nivel.proyectiles:
            if not p.amistoso and distancia((cx, cy), (p.x, p.y)) < radio:
                p.viva = False

    # ==========================================================
    # UPDATE
    # ==========================================================
    def _update_juego(self, dt):
        keys = pygame.key.get_pressed()
        mouse_pos = pygame.mouse.get_pos()
        # corregir mouse a coordenadas de mundo
        mouse_world = (mouse_pos[0] + self.camara_x, mouse_pos[1])
        self.jugador.manejar_input(dt, keys, mouse_world)
        self.jugador.aplicar_fisica(dt, self.nivel.todos_los_solidos())
        self.nivel.actualizar(dt, self.jugador)

        # proyectiles
        ancho_m = self.nivel.ancho
        for p in self.nivel.proyectiles:
            # Sem 9 — Honda rebota sólo en muros incas
            if isinstance(p, Honda):
                p.actualizar(dt, self.nivel.muros_inca() +
                              [pl.rect for pl in self.nivel.plataformas
                               if pl.tipo != "muro_inca"],
                              ancho_m, config.ALTO)
            else:
                p.actualizar(dt, [pl.rect for pl in self.nivel.plataformas],
                              ancho_m, config.ALTO)
            # impacto contra entidades
            r = p.rect()
            if p.amistoso:
                # contra enemigos y boss
                hit_targets = list(self.nivel.enemigos)
                if self.nivel.boss and self.nivel.boss.viva:
                    hit_targets.append(self.nivel.boss)
                if isinstance(p, Laser):
                    # El láser PERFORA: sigue revisando a TODOS los
                    # objetivos en este mismo frame (sin "break"), y sólo
                    # cuenta como hit nuevo a cada enemigo distinto una
                    # única vez (registrar_impacto se encarga de eso).
                    for e in hit_targets:
                        if p.viva and r.colliderect(e.rect_hit()):
                            es_nuevo = p.registrar_impacto(e)
                            if es_nuevo:
                                e.recibir_dano(p.dano)
                                audio.play("golpe", 0.7)
                else:
                    for e in hit_targets:
                        if r.colliderect(e.rect_hit()):
                            e.recibir_dano(p.dano,
                                            stun=isinstance(p, Boleadora))
                            p.viva = False
                            audio.play("golpe", 0.7)
                            break
            else:
                if r.colliderect(self.jugador.rect):
                    self.jugador.recibir_dano(p.dano)
                    p.viva = False
        self.nivel.proyectiles = [p for p in self.nivel.proyectiles if p.viva]

        # cámara sigue al jugador
        objetivo_cam = self.jugador.rect.centerx - config.ANCHO // 2
        self.camara_x += (objetivo_cam - self.camara_x) * 0.12
        self.camara_x = max(0, min(self.camara_x,
                                     self.nivel.ancho - config.ANCHO))

        # game over
        if self.jugador.hp <= 0 or self.jugador.rect.top > config.ALTO + 200:
            if self.estado != config.ESTADO_GAME_OVER:
                audio.play("gameover")
                audio.detener_musica(600)
            self.estado = config.ESTADO_GAME_OVER

        # nivel completado
        if self.nivel.completado:
            self._siguiente_nivel()

    # ==========================================================
    # RENDER
    # ==========================================================
    def _render_juego(self):
        self.pantalla.fill(config.COLOR_FONDO)
        self.nivel.dibujar(self.pantalla, int(self.camara_x))
        self.jugador.dibujar(self.pantalla, int(self.camara_x))
        self._dibujar_apuntado()
        self.hud.dibujar(self.pantalla, self.jugador, self.nivel)

    def _dibujar_apuntado(self):
        cx = self.jugador.rect.centerx - int(self.camara_x)
        cy = self.jugador.rect.centery
        ang = self.jugador.angulo_apuntado
        ex = cx + int(46 * math.cos(ang))
        ey = cy + int(46 * math.sin(ang))
        pygame.draw.line(self.pantalla, (240, 220, 80), (cx, cy), (ex, ey), 2)
        pygame.draw.circle(self.pantalla, (240, 220, 80), (ex, ey), 4)

    def _render_overlay(self, titulo, sub):
        capa = pygame.Surface((config.ANCHO, config.ALTO), pygame.SRCALPHA)
        capa.fill((0, 0, 0, 160))
        self.pantalla.blit(capa, (0, 0))
        t = self.font_g.render(titulo, True, config.COLOR_HUD)
        s = self.font.render(sub, True, config.COLOR_BLANCO)
        self.pantalla.blit(t, ((config.ANCHO - t.get_width()) // 2, 220))
        self.pantalla.blit(s, ((config.ANCHO - s.get_width()) // 2, 320))

    def _render_transicion(self):
        capa = pygame.Surface((config.ANCHO, config.ALTO), pygame.SRCALPHA)
        capa.fill((0, 0, 0, 200))
        self.pantalla.blit(capa, (0, 0))
        t = self.font_g.render(self.mensaje_transicion, True,
                                config.COLOR_HUD)
        self.pantalla.blit(t, ((config.ANCHO - t.get_width()) // 2,
                                config.ALTO // 2 - 40))
        sub = self.font.render("¡Sigue corriendo, chasqui!", True,
                                config.COLOR_BLANCO)
        self.pantalla.blit(sub, ((config.ANCHO - sub.get_width()) // 2,
                                  config.ALTO // 2 + 30))

    def _dibujar_keycap(self, texto, x, y, font, ancho_min=44, alto=36):
        """Dibuja una tecla estilo keycap. Devuelve el rect ocupado."""
        pad_x = 8
        s = font.render(texto, True, (245, 240, 220))
        w = max(ancho_min, s.get_width() + pad_x * 2)
        rect = pygame.Rect(x, y, w, alto)
        # sombra inferior
        sombra = pygame.Rect(x, y + 3, w, alto)
        pygame.draw.rect(self.pantalla, (20, 14, 8), sombra,
                          border_radius=7)
        # cuerpo
        pygame.draw.rect(self.pantalla, (60, 44, 28), rect,
                          border_radius=7)
        # borde superior brillante
        pygame.draw.rect(self.pantalla, config.COLOR_HUD, rect,
                          width=2, border_radius=7)
        # texto
        self.pantalla.blit(
            s, (rect.centerx - s.get_width() // 2,
                rect.centery - s.get_height() // 2))
        return rect

    def _render_menu(self):
        # fondo del valle con overlay degradado
        self.pantalla.blit(assets.cargar_fondo("valle"), (0, 0))
        capa = pygame.Surface((config.ANCHO, config.ALTO), pygame.SRCALPHA)
        capa.fill((0, 0, 0, 150))
        self.pantalla.blit(capa, (0, 0))

        # --- título ---
        titulo = self.font_g.render("CHASQUI RUNNER", True, config.COLOR_HUD)
        subt = self.font_m.render("Mensajero del Imperio", True,
                                   config.COLOR_BLANCO)
        self.pantalla.blit(titulo,
                           ((config.ANCHO - titulo.get_width()) // 2, 60))
        self.pantalla.blit(subt,
                           ((config.ANCHO - subt.get_width()) // 2, 128))

        # --- panel "¿CÓMO JUGAR?" ---
        panel_w, panel_h = 1020, 440
        panel_x = (config.ANCHO - panel_w) // 2
        panel_y = 180
        panel_surf = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        panel_surf.fill((24, 18, 12, 215))
        self.pantalla.blit(panel_surf, (panel_x, panel_y))
        pygame.draw.rect(self.pantalla, config.COLOR_HUD,
                          (panel_x, panel_y, panel_w, panel_h),
                          width=3, border_radius=12)

        # encabezado del panel
        font_titulo = pygame.font.SysFont("arial", 28, bold=True)
        encab = font_titulo.render("¿CÓMO JUGAR?", True, config.COLOR_HUD)
        self.pantalla.blit(encab,
                           (panel_x + (panel_w - encab.get_width()) // 2,
                            panel_y + 14))
        # línea separadora
        pygame.draw.line(self.pantalla, config.COLOR_HUD,
                         (panel_x + 40, panel_y + 54),
                         (panel_x + panel_w - 40, panel_y + 54), 2)

        # secciones con teclas
        font_seccion = pygame.font.SysFont("arial", 15, bold=True)
        font_key = pygame.font.SysFont("arial", 13, bold=True)
        font_desc = pygame.font.SysFont("arial", 15)

        secciones = [
            ("MOVIMIENTO", [
                (["WASD", "/", "←→↑↓"], "Mover y saltar"),
                (["SHIFT"], "Hoja de coca (sprint)"),
            ]),
            ("COMBATE", [
                (["Mouse", "+", "Clic Izq"], "Honda — parábola que rebota"),
                (["Clic Der"], "Boleadora — recta, aturde"),
                (["Q"], "Ataque de Onda (cooldown 8s)"),
            ]),
            ("SISTEMA", [
                (["ENTER"], "Seleccionar nivel"),
                (["1", "·", "2", "·", "3", "·", "4", "·", "5"],
                 "Acceso directo a un nivel"),
                (["ESC"], "Pausa"),
            ]),
        ]

        y = panel_y + 68
        col_keys_x = panel_x + 40
        col_desc_x = panel_x + 380
        for nombre_seccion, filas in secciones:
            t = font_seccion.render(nombre_seccion, True, (255, 200, 90))
            self.pantalla.blit(t, (col_keys_x, y))
            y += 20
            for keys, descripcion in filas:
                x_key = col_keys_x
                for k in keys:
                    if k in ("/", "+", "·"):
                        sep = font_desc.render(k, True, (200, 200, 200))
                        self.pantalla.blit(
                            sep, (x_key + 2, y + 6))
                        x_key += sep.get_width() + 8
                    else:
                        r = self._dibujar_keycap(k, x_key, y, font_key,
                                                  ancho_min=32, alto=26)
                        x_key += r.width + 4
                d = font_desc.render(descripcion, True, config.COLOR_BLANCO)
                self.pantalla.blit(d, (col_desc_x, y + 5))
                y += 32
            y += 4

        # --- call to action ---
        cta_font = pygame.font.SysFont("arial", 26, bold=True)
        # parpadeo suave
        parpadeo = (pygame.time.get_ticks() // 500) % 2 == 0
        col_cta = config.COLOR_HUD if parpadeo else (255, 240, 180)
        cta = cta_font.render("Pulsa ENTER para empezar",
                               True, col_cta)
        self.pantalla.blit(cta,
                           ((config.ANCHO - cta.get_width()) // 2,
                            panel_y + panel_h + 26))

        # --- footer ---
        nota = pygame.font.SysFont("arial", 14, italic=True).render(
            "UCAL 2026-1 · Cálculo Trigonométrico · Mag. Renzo Barturén",
            True, (210, 210, 210))
        self.pantalla.blit(nota, ((config.ANCHO - nota.get_width()) // 2,
                                   config.ALTO - 30))

    # ----------------------------------------------------------
    def _tarjetas_layout(self):
        """Devuelve (rect, idx) para cada tarjeta del selector."""
        n = len(self.niveles_clases)
        ancho_card = 220
        alto_card = 280
        gap = 18
        total = n * ancho_card + (n - 1) * gap
        x0 = (config.ANCHO - total) // 2
        y0 = 260
        out = []
        for i in range(n):
            r = pygame.Rect(x0 + i * (ancho_card + gap), y0,
                             ancho_card, alto_card)
            out.append((r, i))
        return out

    def _tarjeta_bajo_mouse(self, pos):
        for r, i in self._tarjetas_layout():
            if r.collidepoint(pos):
                return i
        return None

    def _render_seleccion(self):
        # fondo: degradado oscuro con el del nivel seleccionado tenue detrás
        self.pantalla.fill((10, 12, 20))
        bg = assets.cargar_fondo(MUSICA_NIVEL[self.seleccion_idx])
        bg_tenue = bg.copy()
        capa = pygame.Surface((config.ANCHO, config.ALTO))
        capa.fill((0, 0, 0))
        capa.set_alpha(170)
        self.pantalla.blit(bg_tenue, (0, 0))
        self.pantalla.blit(capa, (0, 0))

        # título
        t = self.font_g.render("SELECCIONA NIVEL", True, config.COLOR_HUD)
        self.pantalla.blit(t,
                           ((config.ANCHO - t.get_width()) // 2, 110))
        sub = self.font.render(
            "← →  para navegar    ENTER  para jugar    ESC  volver",
            True, config.COLOR_BLANCO)
        self.pantalla.blit(sub,
                           ((config.ANCHO - sub.get_width()) // 2, 200))

        # tarjetas
        font_nombre = pygame.font.SysFont("arial", 18, bold=True)
        font_num = pygame.font.SysFont("arial", 22, bold=True)
        for r, i in self._tarjetas_layout():
            seleccionada = (i == self.seleccion_idx)
            mini = assets.cargar_fondo(MUSICA_NIVEL[i])
            mini_small = pygame.transform.smoothscale(
                mini, (r.width - 16, 120))
            # fondo de tarjeta
            color_borde = (250, 220, 110) if seleccionada else (90, 90, 100)
            grosor = 4 if seleccionada else 2
            pygame.draw.rect(self.pantalla,
                              (28, 30, 44) if seleccionada else (18, 20, 30),
                              r, border_radius=10)
            self.pantalla.blit(mini_small, (r.x + 8, r.y + 8))
            pygame.draw.rect(self.pantalla, color_borde, r,
                              grosor, border_radius=10)

            # badge del número en esquina superior izquierda de la imagen
            badge = pygame.Rect(r.x + 14, r.y + 14, 32, 32)
            pygame.draw.rect(self.pantalla, (20, 14, 8), badge,
                              border_radius=6)
            pygame.draw.rect(self.pantalla, color_borde, badge,
                              width=2, border_radius=6)
            num = font_num.render(str(i + 1), True, color_borde)
            self.pantalla.blit(num,
                                (badge.centerx - num.get_width() // 2,
                                 badge.centery - num.get_height() // 2))

            # nombre del nivel — ancho completo de la tarjeta, ajustado
            nombre, desc = self._nivel_descripciones[i]
            tn = font_nombre.render(nombre, True, config.COLOR_BLANCO)
            if tn.get_width() > r.width - 24:
                # achicar más si todavía no cabe
                ff_fit = pygame.font.SysFont("arial", 15, bold=True)
                tn = ff_fit.render(nombre, True, config.COLOR_BLANCO)
            self.pantalla.blit(
                tn, (r.centerx - tn.get_width() // 2, r.y + 142))

            # descripción
            ff = pygame.font.SysFont("arial", 13)
            y = r.y + 174
            for linea in desc.split("\n"):
                t = ff.render(linea, True, (210, 210, 210))
                self.pantalla.blit(t, (r.x + 12, y))
                y += 17
            # check si el nivel es el actual del progreso de campaña
            if seleccionada:
                pico = pygame.Surface((r.width, 6))
                pico.fill((250, 220, 110))
                self.pantalla.blit(pico, (r.x, r.y - 8))

    def _render_victoria(self):
        self.pantalla.blit(assets.cargar_fondo("ingapirca"), (0, 0))
        capa = pygame.Surface((config.ANCHO, config.ALTO), pygame.SRCALPHA)
        capa.fill((0, 0, 0, 160))
        self.pantalla.blit(capa, (0, 0))
        t = self.font_g.render("¡QUIPU ENTREGADO!", True, config.COLOR_HUD)
        self.pantalla.blit(t, ((config.ANCHO - t.get_width()) // 2, 220))
        s = self.font.render(
            "Wayra cumplió la misión.  Pulsa M para volver al menú.",
            True, config.COLOR_BLANCO)
        self.pantalla.blit(s, ((config.ANCHO - s.get_width()) // 2, 320))


# ============================================================
if __name__ == "__main__":
    Juego().run()