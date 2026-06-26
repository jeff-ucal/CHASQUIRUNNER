"""
physics.py — Helpers trigonométricos y de colisión.
Centraliza la matemática reutilizable del proyecto (Unidades 1-3 del sílabo).
"""
import math
import pygame


def angulo_entre(p_origen, p_destino): # Devuelve el ángulo en RADIANES entre dos puntos, relativo al eje X positivo.

    dx = p_destino[0] - p_origen[0]
    dy = p_destino[1] - p_origen[1]
    return math.atan2(dy, dx)



def vector_desde_angulo(theta, magnitud=1.0): # Devuelve el vector (vx, vy) con la dirección dada por theta (en radianes) y la longitud dada por magnitud. Usamos cos(theta) para la componente X y sen(theta) para la componente Y, porque en pantalla el eje Y positivo va hacia abajo.

    return (magnitud * math.cos(theta), magnitud * math.sin(theta))


def normalizar(vx, vy): # Devuelve el vector unitario (con longitud 1) en la misma dirección que (vx, vy). Si el vector es (0, 0), devuelve (0, 0) para evitar división por cero.
  
    m = math.hypot(vx, vy)
    if m == 0:
        return (0.0, 0.0)
    return (vx / m, vy / m)


def distancia(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])



def oscilacion(t, amplitud, omega, fase=0.0): # Devuelve el valor de una oscilación senoidal en función del tiempo t, con la fórmula Δy = A·sen(ωt + φ). Útil para efectos decorativos como el bobbing de los items (Sem 3) o el movimiento vertical de los troncos (Nivel 1).
   
    return amplitud * math.sin(omega * t + fase)



def reflejar(vx, vy, nx, ny): # Devuelve el vector reflejado de (vx, vy) contra una superficie con normal (nx, ny). La normal debe ser unitaria. Usamos la fórmula de reflexión: r = v - 2·(v·n)·n, donde v es el vector incidente, n es la normal y r es el vector reflejado.
   
    producto = vx * nx + vy * ny
    rx = vx - 2.0 * producto * nx
    ry = vy - 2.0 * producto * ny
    return rx, ry


def normal_desde_aabb(rect, punto): # Devuelve el vector normal unitario (nx, ny) que apunta desde el rectángulo hacia el punto dado. Es útil para calcular la dirección de rebote al colisionar contra un sólido (Sem 9). La normal se calcula comparando la posición del punto con los bordes del rectángulo y determinando cuál es el eje dominante.

    cx, cy = rect.centerx, rect.centery
    dx = punto[0] - cx
    dy = punto[1] - cy
    # razón sobre semilados — el eje dominante define la cara
    rx = dx / (rect.width * 0.5 + 1e-6)
    ry = dy / (rect.height * 0.5 + 1e-6)
    if abs(rx) > abs(ry):
        return (1.0, 0.0) if rx > 0 else (-1.0, 0.0)
    return (0.0, 1.0) if ry > 0 else (0.0, -1.0)


# ============================================================
# Sem 10 — Rayos: detección rayo-AABB (slab method)
# ============================================================
def raycast_aabb(origen, direccion, longitud_max, rects): # Devuelve (rect, t) del primer rectángulo en 'rects' que intersecta el rayo definido por 'origen' y 'direccion', o (None, None) si no hay intersección dentro de 'longitud_max'. Usa el método de los slabs para rayos-AABB.
 
    ox, oy = origen
    dx, dy = direccion
    mejor_t = longitud_max
    mejor_rect = None
    for r in rects:
        # evitar division por cero
        inv_dx = 1.0 / dx if dx != 0 else float("inf")
        inv_dy = 1.0 / dy if dy != 0 else float("inf")
        t1 = (r.left - ox) * inv_dx
        t2 = (r.right - ox) * inv_dx
        t3 = (r.top - oy) * inv_dy
        t4 = (r.bottom - oy) * inv_dy
        tmin = max(min(t1, t2), min(t3, t4))
        tmax = min(max(t1, t2), max(t3, t4))
        if tmax < 0 or tmin > tmax or tmin > longitud_max:
            continue
        if 0 <= tmin < mejor_t:
            mejor_t = tmin
            mejor_rect = r
    return mejor_rect, mejor_t


def punto_en_cono(origen, direccion, semiangulo_rad, alcance, objetivo): # Devuelve True si 'objetivo' está dentro del cono definido por 'origen', 'direccion' (vector unitario), 'semiangulo_rad' (en radianes) y 'alcance'. Es útil para detectar si un enemigo está dentro del campo de visión de otro (Sem 10).
   
    dx = objetivo[0] - origen[0]
    dy = objetivo[1] - origen[1]
    dist = math.hypot(dx, dy)
    if dist > alcance or dist == 0:
        return False
    # producto punto contra el eje del cono
    cos_ang = (dx * direccion[0] + dy * direccion[1]) / dist
    cos_ang = max(-1.0, min(1.0, cos_ang))
    angulo = math.acos(cos_ang)
    return angulo <= semiangulo_rad



def girar_hacia(angulo_actual, angulo_objetivo, paso): # Devuelve un nuevo ángulo que es el resultado de girar 'angulo_actual' hacia 'angulo_objetivo' con un máximo de 'paso' radianes por llamada. Es útil para rotar gradualmente hacia un objetivo sin pasar de largo (Sem 10). El giro se hace en la dirección más corta (sentido horario o antihorario).
   
    diff = (angulo_objetivo - angulo_actual + math.pi) % (2 * math.pi) - math.pi
    if abs(diff) < paso:
        return angulo_objetivo
    return angulo_actual + paso * (1 if diff > 0 else -1)



def punto_circular(centro, radio, omega, t, fase=0.0): # Devuelve la posición (x, y) de un punto que se mueve en un círculo con centro 'centro', radio 'radio', velocidad angular 'omega' (en rad/s), tiempo 't' y fase 'fase' (en radianes). Usa las fórmulas paramétricas del círculo: x = cx + R·cos(ωt + φ), y = cy + R·sen(ωt + φ).
  
  
    cx, cy = centro
    return (cx + radio * math.cos(omega * t + fase),
            cy + radio * math.sin(omega * t + fase))


def punto_espiral_arquimedes(centro, a, theta):
    """r(θ) = a·θ ; convertido a cartesiano. Boss fase 2."""
    cx, cy = centro
    r = a * theta
    return (cx + r * math.cos(theta), cy + r * math.sin(theta))


def punto_rosa(centro, a, k, theta):
    """r(θ) = a·cos(kθ)  — rosa polar (boss combo)."""
    cx, cy = centro
    r = a * math.cos(k * theta)
    return (cx + r * math.cos(theta), cy + r * math.sin(theta))


# ============================================================
# Colisiones AABB sencillas
# ============================================================
def resolver_colision_axis(rect_movil, rects_solidos, vx, vy): # Devuelve (en_piso, choco_pared) después de mover rect_movil por (vx, vy) y resolver colisiones contra rects_solidos. en_piso es True si el rect_movil quedó apoyado sobre un sólido después de la resolución, y choco_pared es True si hubo colisión horizontal contra una pared (para saber si se debe invertir la dirección al correr por el altiplano).

    en_piso = False
    choco_pared = False
    # ---- eje X ----
    rect_movil.x += int(round(vx))
    for s in rects_solidos:
        if rect_movil.colliderect(s):
            if vx > 0:
                rect_movil.right = s.left
            elif vx < 0:
                rect_movil.left = s.right
            choco_pared = True
    # ---- eje Y ----
    rect_movil.y += int(round(vy))
    for s in rects_solidos:
        if rect_movil.colliderect(s):
            if vy > 0:
                rect_movil.bottom = s.top
                en_piso = True
            elif vy < 0:
                rect_movil.top = s.bottom
    # ---- ground check tolerante (anti-flicker) ----
    if not en_piso and vy >= 0:
        check = rect_movil.copy()
        check.y += 2
        for s in rects_solidos:
            if check.colliderect(s) and rect_movil.bottom <= s.top + 2:
                en_piso = True
                # snap exacto al piso
                rect_movil.bottom = s.top
                break
    return en_piso, choco_pared
