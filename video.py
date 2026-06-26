
import os
import time
import pygame
import config

try:
    import cv2          # type: ignore
    _CV2_OK = True
except Exception:
    _CV2_OK = False


def hay_soporte_video():
    return _CV2_OK


def hay_trailer():
    ruta = os.path.join(config.ASSETS, "video", "trailer.mp4")
    return os.path.exists(ruta)


def _extraer_audio_si_falta(ruta_video, ruta_audio):

    if os.path.exists(ruta_audio):
        return True
    if not os.path.exists(ruta_video):
        return False
    try:
        import imageio_ffmpeg  # type: ignore
        import subprocess
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        cmd = [ffmpeg, "-y", "-i", ruta_video, "-vn",
               "-acodec", "libvorbis", "-q:a", "5", ruta_audio]
        subprocess.run(cmd, check=True,
                       stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)
        return os.path.exists(ruta_audio)
    except Exception as e:
        print(f"[video] no se pudo extraer audio del trailer: {e}")
        return False


def reproducir_trailer(pantalla, clock, permitir_saltar=True):
    
    if not _CV2_OK:
        return "sin_opencv"
    ruta_video = os.path.join(config.ASSETS, "video", "trailer.mp4")
    ruta_audio = os.path.join(config.ASSETS, "video", "trailer.ogg")
    if not os.path.exists(ruta_video):
        return "sin_video"

    cap = cv2.VideoCapture(ruta_video)
    if not cap.isOpened():
        return "no_abre"

    fps_video = cap.get(cv2.CAP_PROP_FPS) or 30
    delay_frame = 1.0 / fps_video
    ancho_pantalla, alto_pantalla = pantalla.get_size()

    # Si solo hay trailer.mp4, extraer audio a trailer.ogg
    _extraer_audio_si_falta(ruta_video, ruta_audio)

    # Arrancar audio del trailer (si existe)
    audio_iniciado = False
    if os.path.exists(ruta_audio):
        try:
            pygame.mixer.music.stop()
            pygame.mixer.music.load(ruta_audio)
            pygame.mixer.music.set_volume(0.8)
            pygame.mixer.music.play()
            audio_iniciado = True
        except Exception as e:
            print(f"[video] audio del trailer falló: {e}")

    font = pygame.font.SysFont("arial", 14, italic=True)
    t_inicio = time.time()
    saltado = False
    frame_idx = 0
    # Periodo de gracia: descartar eventos viejos (clics de foco al abrir
    # la ventana, etc.) y no permitir saltar durante el primer segundo.
    pygame.event.clear()
    GRACIA_S = 1.0

    while True:
        t_actual = time.time() - t_inicio
        # ¿usuario quiere saltar?
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                cap.release()
                if audio_iniciado:
                    pygame.mixer.music.stop()
                pygame.quit()
                import sys
                sys.exit()
            if (permitir_saltar and ev.type == pygame.KEYDOWN
                    and t_actual > GRACIA_S):
                if ev.key in (pygame.K_SPACE, pygame.K_RETURN,
                              pygame.K_ESCAPE):
                    saltado = True
        if saltado:
            break

        ok, frame = cap.read()
        if not ok:
            break  # fin del video

        # BGR -> RGB y redimensionar manteniendo aspect (letterbox)
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, _ = frame.shape
        escala = min(ancho_pantalla / w, alto_pantalla / h)
        nw, nh = int(w * escala), int(h * escala)
        frame = cv2.resize(frame, (nw, nh), interpolation=cv2.INTER_AREA)

        # cv2 entrega (H, W, 3) en orden RGB; necesitamos transponer
        surf = pygame.image.frombuffer(frame.tobytes(), (nw, nh), "RGB")
        pantalla.fill((0, 0, 0))
        pantalla.blit(surf, ((ancho_pantalla - nw) // 2,
                              (alto_pantalla - nh) // 2))

        # pista para saltar
        if permitir_saltar:
            t = font.render("Pulsa ESPACIO para saltar",
                             True, (220, 220, 220))
            pantalla.blit(t, (ancho_pantalla - t.get_width() - 16,
                              alto_pantalla - 26))

        pygame.display.flip()

        # respetar el framerate del video
        clock.tick(int(fps_video))
        frame_idx += 1

    cap.release()
    if audio_iniciado:
        pygame.mixer.music.fadeout(400)
    return "ok"


def render_aviso_sin_opencv(pantalla):
    """Muestra texto explicando cómo instalar opencv."""
    pantalla.fill((10, 10, 16))
    f = pygame.font.SysFont("arial", 24, bold=True)
    f2 = pygame.font.SysFont("consolas", 18)
    lineas = [
        "Trailer detectado pero falta OpenCV.",
        "",
        "Para reproducir el trailer ejecuta:",
        "",
        "    pip install opencv-python",
        "",
        "Pulsa cualquier tecla para continuar al menú...",
    ]
    y = 220
    for line in lineas:
        font = f if line and not line.startswith("    ") else f2
        col = (240, 220, 130) if line and not line.startswith("    ") \
              else (180, 220, 240)
        t = font.render(line, True, col)
        pantalla.blit(t,
                      ((config.ANCHO - t.get_width()) // 2, y))
        y += 36
    pygame.display.flip()
    # esperar tecla
    while True:
        ev = pygame.event.wait()
        if ev.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            return
        if ev.type == pygame.QUIT:
            pygame.quit()
            import sys
            sys.exit()
