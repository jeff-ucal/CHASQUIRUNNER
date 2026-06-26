import math
import pygame
import config
import assets
import audio
from physics import resolver_colision_axis, angulo_entre


# Umbrales de cambio de estado (entrada > salida para evitar flicker)
UMBRAL_ENTRA_CORRIENDO = 70
UMBRAL_SALE_CORRIENDO = 22
UMBRAL_SALTO = 80
UMBRAL_CAIDA = 80
DURACION_MIN_ESTADO = 0.05       # mínimo 50 ms — transiciones más vivas


class Wayra:
    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, 50, 96)
        self.vx = 0.0
        self.vy = 0.0
        self.en_piso = False
        self.facing = 1   # +1 mira derecha, -1 mira izquierda
        self.hp = config.WAYRA_HP_MAX
        self.hp_max = config.WAYRA_HP_MAX
        self.invulnerable = 0.0
        # inventario
        self.quipus = 0
        self.coca = 0
        self.pututo = 0
        # buffs / estados de física
        self.boost_t = 0.0
        self.angulo_apuntado = 0.0
        self.en_hielo = False
        self.viento = (0.0, 0.0)
        # cooldowns
        self.cd_honda = 0.0
        self.cd_boleadora = 0.0
        self.cd_laser = 0.0
        # animación
        self.anims = assets.cargar_anim_wayra(alto=110)
        self.estado = "parado"
        self.t_estado = 0.0
        self.t_tirar = 0.0
        # mejor feel del salto
        self.coyote_t = 0.0
        self.buffer_salto = 0.0
        # Onda expansiva (Sem 11 — empuje radial)
        self.cd_onda = 0.0
        self.onda_t = 0.0
        self.onda_radio_actual = 0
        self.onda_origen = (0, 0)
        # bobbing al correr / deslizar al parar
        self.bobbing = 0.0
        self._bob_persist = 0.0
        # squash & stretch (animación procedural)
        self.squash_t = 0.0       # tiempo restante del squash
        self.squash_tipo = None   # "salto" o "aterrizaje"

    # ------------------------------------------------------------
    def velocidad_efectiva(self):
        v = config.WAYRA_VEL
        if self.boost_t > 0:
            v *= 1.5
        return v

    # ------------------------------------------------------------
    def manejar_input(self, dt, keys, mouse_pos): # Actualiza la velocidad y estado de Wayra según el input del jugador. dt es el tiempo en segundos desde la última actualización, keys es el diccionario de teclas presionadas, y mouse_pos es la posición actual del mouse (para apuntar). Esta función no mueve a Wayra ni aplica física, sólo actualiza su estado interno (velocidad, animación, timers) según el input.
   

        # --- MOVIMIENTO HORIZONTAL ---
        # ax es el signo de la intención del jugador: -1 izq, +1 der, 0 quieto.
        # No es la velocidad: es la DIRECCIÓN que el jugador pide.
        ax = 0.0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            ax = -1.0
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            ax = 1.0

        # velocidad objetivo = dirección * rapidez (rapidez sube si hay coca)
        v_obj = ax * self.velocidad_efectiva()
        if self.en_hielo:
            #  Nivel Altiplano: el hielo "recuerda" la velocidad anterior.
            # Interpolación lineal hacia v_obj con factor 0.05 (5% por frame):
            #   vx_nuevo = vx_viejo + (v_obj - vx_viejo) * 0.05
            # Cuanto más chico el factor, más resbaloso se siente el piso.
            self.vx += (v_obj - self.vx) * 0.05
        else:
            # Piso normal: arcade. Snap directo a v_obj al presionar,
            # y al soltar la velocidad cae rápido (sin deslizamiento).
            if ax != 0:
                self.vx = v_obj
            else:
                self.vx *= 0.55

        
        # Se aplican dos "trucos" típicos de plataformas para que el salto
        # se sienta bien (no requiere precisión perfecta del jugador):
        #   1) buffer_salto  → si pulsas SALTO 0.12 s ANTES de tocar piso,
        #                       el juego "recuerda" la intención y salta
        #                       en cuanto aterrizas.
        #   2) coyote_t      → tras CAERTE del borde, durante 0.10 s todavía
        #                       puedes saltar (como el Coyote en los dibujos).
        wants_jump = keys[pygame.K_SPACE] or keys[pygame.K_w] \
                      or keys[pygame.K_UP]
        if wants_jump:
            self.buffer_salto = 0.12
        if self.buffer_salto > 0 and self.coyote_t > 0:
            # Impulso vertical inicial: vy0 = -V_SALTO. Negativo porque en
            # pantalla "arriba" es y menor. Luego la gravedad (en aplicar_fisica)
            # ejecutará y(t) = y0 + vy0·t + ½·g·t² (Sem 6).
            self.vy = -config.WAYRA_VEL_SALTO
            self.en_piso = False
            self.buffer_salto = 0
            self.coyote_t = 0
            audio.play("salto", 0.6)
            # animación procedural: el cuerpo se estira al despegar
            self.squash_t = 0.08
            self.squash_tipo = "salto"
        # Variable jump height: si SUELTAS el botón antes de llegar al pico,
        # cortamos la velocidad ascendente. → toque corto = salto bajo,
        # mantener pulsado = salto alto.
        if (not wants_jump) and self.vy < -240:
            self.vy = -240

        # --- APUNTADO AL MOUSE (Sem 1) ---
        # θ = atan2(dy, dx) devuelve el ángulo en radianes desde el centro
        # de Wayra HACIA el cursor, cubriendo los 4 cuadrantes (-π..π).
        # Este θ es el que después se usa para descomponer las piedras en
        # vx = v·cosθ ; vy = v·senθ  (ver projectiles.py).
        cx, cy = self.rect.center
        self.angulo_apuntado = angulo_entre((cx, cy), mouse_pos)

        # Dirección de la mirada (espejado del sprite): si Wayra se está
        # moviendo, mira hacia donde va; si está quieto, mira hacia el mouse.
        # Usamos cos(θ): positivo → mouse a la derecha; negativo → a la izq.
        if self.vx > 25:
            self.facing = 1
        elif self.vx < -25:
            self.facing = -1
        else:
            self.facing = 1 if math.cos(self.angulo_apuntado) >= 0 else -1

        # --- timers ---
        for atrib in ("boost_t", "invulnerable", "cd_honda", "cd_boleadora",
                       "cd_laser", "t_tirar", "coyote_t", "buffer_salto",
                       "cd_onda", "onda_t", "squash_t"):
            val = getattr(self, atrib)
            if val > 0:
                setattr(self, atrib, max(0.0, val - dt))

        self.t_estado += dt
        # Bobbing senoidal al correr (Sem 3 — y = A·sen(ωt))
        # A = 3 px (amplitud, cuánto sube/baja la cabeza)
        # ω ≈ 22 rad/s (frecuencia, qué tan rápido oscila)
        # Es exactamente el mismo tipo de función que mueve los puentes
        # del Nivel 2 y el péndulo del Nivel 3, sólo que aquí se usa para
        # animar el "rebote" del personaje al correr.
        if abs(self.vx) > 40:
            self.bobbing = 3 * math.sin(self.t_estado * 18 + self.t_estado * 4)
            self._bob_persist = 0.18   # se mantendrá 0.18s tras frenar
        else:
            self._bob_persist = max(0.0, self._bob_persist - dt)
            if self._bob_persist > 0:
                # bobbing reducido para transición visible
                self.bobbing = 2 * math.sin(self.t_estado * 22) \
                                 * (self._bob_persist / 0.18)
            else:
                self.bobbing *= 0.7
        # actualizar radio de onda mientras está activa
        if self.onda_t > 0:
            progreso = 1 - (self.onda_t / config.WAYRA_ONDA_DURACION)
            self.onda_radio_actual = int(config.WAYRA_ONDA_RADIO * progreso)

    # ------------------------------------------------------------
    def aplicar_fisica(self, dt, solidos): # Aplica la física: gravedad y colisiones. dt es el tiempo en segundos desde la última actualización, y solidos es la lista de rectángulos sólidos contra los que se debe resolver colisiones. Esta función actualiza la posición de Wayra según su velocidad, aplica gravedad, y resuelve colisiones contra el entorno (piso, paredes). También maneja la detección de aterrizaje para animaciones.
  
        if abs(self.vy) < 100 and not self.en_piso:
            g_eff = config.G * 0.85     # apex breve — sensación de "hang time"
        elif self.vy > 0:
            g_eff = config.G * 1.45     # caída rápida — no se siente flotando
        else:
            g_eff = config.G
        self.vy += g_eff * dt            # vy ← vy + g·dt   (1ª integral)
        self.vy = min(self.vy, 1800)     # cap de caída terminal (anti túnel)

        antes_piso = self.en_piso
        vy_antes = self.vy
        en_piso, _ = resolver_colision_axis(
            self.rect, solidos, self.vx * dt, self.vy * dt)
        self.en_piso = en_piso
        if en_piso and self.vy > 0:
            self.vy = 0
        # detección de aterrizaje: estaba en aire y ahora está en piso
        if (not antes_piso) and en_piso and vy_antes > 400:
            self.squash_t = 0.09
            self.squash_tipo = "aterrizaje"
        if antes_piso and not en_piso:
            self.coyote_t = 0.10
        elif en_piso:
            self.coyote_t = 0.10

        if self.rect.left < 0:
            self.rect.left = 0

    # ------------------------------------------------------------
    def recibir_dano(self, n=1):
        if self.invulnerable > 0:
            return
        self.hp = max(0, self.hp - n)
        self.invulnerable = 1.0
        audio.play("dano")

    def curar(self, n=1):
        self.hp = min(self.hp_max, self.hp + n)

    def marcar_disparo(self):
        # animación de tiro más corta para que no se sienta "trabada"
        self.t_tirar = 0.12

    # ------------------------------------------------------------
    def lanzar_onda(self): # Activa la onda expansiva de Wayra. Si ya está activa o en cooldown, no hace nada y devuelve False. Si se activa correctamente, devuelve True y la onda comenzará a expandirse desde el centro de Wayra, empujando a enemigos y objetos cercanos (ver main.py para la lógica de empuje). Esta función se llama al usar el ataque final (Sem 11 — empuje radial).
      
        if self.cd_onda > 0:
            return False
        self.cd_onda = config.WAYRA_ONDA_CD
        self.onda_t = config.WAYRA_ONDA_DURACION
        self.onda_origen = self.rect.center
        self.onda_radio_actual = 0
        return True

    def onda_activa(self):
        return self.onda_t > 0

    # ------------------------------------------------------------
    def _cambiar_estado(self, nuevo): # Cambia el estado de animación a 'nuevo' si es diferente al actual, aplicando histéresis para evitar flicker. 'nuevo' es el estado calculado por _calcular_estado() según la situación actual (velocidad, si está en piso, etc.). La histéresis hace que ciertos estados duren al menos DURACION_MIN_ESTADO segundos, o que los estados de ataque/tirando tengan prioridad visual aunque el cálculo diga que ya no deberían estar activos.
      
        instant_in = nuevo in ("tirando", "ataque_final")
        instant_out = self.estado in ("tirando", "ataque_final")
        if nuevo != self.estado:
            if instant_in or instant_out \
                    or self.t_estado >= DURACION_MIN_ESTADO:
                self.estado = nuevo
                self.t_estado = 0.0

    def _calcular_estado(self):
        # prioridad: ataque > tirando > aéreo > corriendo > parado
        if self.onda_t > 0:
            return "ataque_final"
        if self.t_tirar > 0:
            return "tirando"
        if not self.en_piso:
            if self.vy < -UMBRAL_SALTO:
                return "saltando"
            elif self.vy > UMBRAL_CAIDA:
                return "descendiendo"
            else:
                # corto plano (apex del salto) — mantiene el estado anterior
                # aéreo en lugar de flipear a parado
                return self.estado if self.estado in (
                    "saltando", "descendiendo") else "saltando"
        # en el piso: histéresis entre corriendo y parado
        if self.estado == "corriendo":
            if abs(self.vx) > UMBRAL_SALE_CORRIENDO:
                return "corriendo"
            return "parado"
        else:
            if abs(self.vx) > UMBRAL_ENTRA_CORRIENDO:
                return "corriendo"
            return "parado"

    # ------------------------------------------------------------
    def dibujar(self, surf, camara_x):
        nuevo_estado = self._calcular_estado()
        self._cambiar_estado(nuevo_estado)

        # parpadeo cuando invulnerable
        if self.invulnerable > 0 and int(self.invulnerable * 10) % 2 == 0:
            self._dibujar_onda(surf, camara_x)
            return

        # Si está pasando de corriendo→parado, mantén la sprite "corriendo"
        # un breve instante para dar sensación de "deslizar al frenar"
        estado_visual = self.estado
        if self.estado == "parado" and self._bob_persist > 0 \
                and self.en_piso:
            estado_visual = "corriendo"
        spr = self.anims.get(estado_visual, self.anims["parado"])
        if self.facing == -1:
            spr = pygame.transform.flip(spr, True, False)

        sw, sh = spr.get_size()

        # ============ SQUASH & STRETCH PROCEDURAL ============
        scale_x = 1.0
        scale_y = 1.0

        if self.squash_t > 0:
            # squash sutil — no debe entorpecer la sensación de control
            if self.squash_tipo == "salto":
                k = self.squash_t / 0.08
                scale_y = 1.0 + 0.08 * k
                scale_x = 1.0 - 0.05 * k
            elif self.squash_tipo == "aterrizaje":
                k = self.squash_t / 0.09
                scale_y = 1.0 - 0.12 * k
                scale_x = 1.0 + 0.09 * k

        elif estado_visual == "corriendo":
            # ciclo de caminata MUY sutil
            cycle = math.sin(self.t_estado * 18)
            scale_y = 1.0 + 0.025 * cycle
            scale_x = 1.0 - 0.015 * cycle

        # aplicar el squash si difiere notablemente de identidad
        if abs(scale_x - 1.0) > 0.01 or abs(scale_y - 1.0) > 0.01:
            nw = max(2, int(sw * scale_x))
            nh = max(2, int(sh * scale_y))
            spr = pygame.transform.smoothscale(spr, (nw, nh))
            sw, sh = nw, nh

        # ============ POSICIÓN ============
        x = self.rect.centerx - sw // 2 - camara_x
        offset_y = 0
        if estado_visual == "corriendo":
            offset_y = int(self.bobbing)
        # los pies SIEMPRE tocan el suelo (alineado por bottom)
        y = self.rect.bottom - sh + offset_y
        surf.blit(spr, (x, y))

        self._dibujar_onda(surf, camara_x)

    # ------------------------------------------------------------
    def _dibujar_onda(self, surf, camara_x): # Dibuja la onda expansiva alrededor de Wayra cuando está activa. La onda es un círculo que crece desde el centro de Wayra, con un halo externo y un anillo brillante, ambos con transparencia que disminuye a medida que la onda se expande. camara_x es el desplazamiento horizontal de la cámara para dibujar en la posición correcta.
  
        if self.onda_t <= 0:
            return
        ox = self.onda_origen[0] - camara_x
        oy = self.onda_origen[1]
        r = max(1, self.onda_radio_actual)
        alpha = max(0, min(255,
                            int(220 * (self.onda_t / config.WAYRA_ONDA_DURACION))))
        capa = pygame.Surface((r * 2 + 8, r * 2 + 8), pygame.SRCALPHA)
        # halo externo
        pygame.draw.circle(capa, (255, 230, 120, alpha // 2),
                           (r + 4, r + 4), r, 6)
        # anillo brillante
        pygame.draw.circle(capa, (255, 255, 240, alpha),
                           (r + 4, r + 4), r, 3)
        surf.blit(capa, (ox - r - 4, oy - r - 4))