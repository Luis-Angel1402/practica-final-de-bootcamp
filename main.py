# main.py
"""
The Quest - versión final (JSON records + progress, imágenes opcionales, landing desde la derecha).
- Requisitos: Python 3.8+, pygame
- Ejecutar: python main.py
"""

import pygame
import random
import json
import os
import sys
from datetime import datetime
from math import cos, sin, radians

# ---------------- CONFIG ----------------
WIDTH, HEIGHT = 900, 600
FPS = 60
TOP_N = 5
RECORDS_FILE = "records.json"
PROGRESS_FILE = "progress.json"
ASSETS_DIR = "assets"

NUM_LEVELS = 3
MIN_OBS = 10
MAX_OBS = 30

# Colors
WHITE = (255, 255, 255)
HUD_COLOR = (220, 220, 220)
BG = (8, 12, 22)
EXPLOSION_COLOR = (255, 160, 60)

# ---------------- JSON HELPERS ----------------
def atomic_write_json(data, path):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)

def load_json(path):
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None

def load_records():
    d = load_json(RECORDS_FILE)
    return d if isinstance(d, list) else []

def save_records(records):
    atomic_write_json(records, RECORDS_FILE)

def qualifies_for_top(score):
    recs = load_records()
    if len(recs) < TOP_N:
        return True
    return score > recs[-1]["score"]

def insert_record(initials, score):
    recs = load_records()
    recs.append({"initials": initials, "score": score, "when": datetime.utcnow().isoformat()})
    recs.sort(key=lambda r: r["score"], reverse=True)
    recs = recs[:TOP_N]
    save_records(recs)

def load_progress():
    return load_json(PROGRESS_FILE)

def save_progress(level_index, score, lives):
    data = {"level_index": level_index, "score": score, "lives": lives, "when": datetime.utcnow().isoformat()}
    atomic_write_json(data, PROGRESS_FILE)

def clear_progress():
    try:
        if os.path.exists(PROGRESS_FILE):
            os.remove(PROGRESS_FILE)
    except Exception:
        pass

# ---------------- PYGAME INIT ----------------
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("THE QUEST")
clock = pygame.time.Clock()
FONT = pygame.font.SysFont("dejavusans", 20)
BIG_FONT = pygame.font.SysFont("dejavusans", 48)
SMALL_FONT = pygame.font.SysFont("dejavusans", 16)

# ---------------- ASSETS (optional) ----------------
def load_image(path):
    try:
        return pygame.image.load(path).convert_alpha()
    except Exception:
        return None

ship_img = load_image(os.path.join(ASSETS_DIR, "nave.png"))
asteroid_img = load_image(os.path.join(ASSETS_DIR, "asteroide.png"))
earth_img = load_image(os.path.join(ASSETS_DIR, "tierra.png"))

# ---------------- ENTITIES ----------------
class Ship:
    def __init__(self):
        if ship_img:
            surf = ship_img.copy()
            # scale to reasonable height
            max_h = 48
            scale = max_h / surf.get_height()
            new_w = int(surf.get_width() * scale)
            new_h = int(surf.get_height() * scale)
            self.surface = pygame.transform.smoothscale(surf, (new_w, new_h))
            self.width, self.height = self.surface.get_size()
        else:
            self.surface = None
            self.width, self.height = 64, 36
        self.base_x = 40
        self.x = self.base_x
        self.y = HEIGHT // 2 - self.height // 2
        self.speed = 6
        self.vy = 0
        self.lives = 3

    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), self.width, self.height)

    def update(self):
        self.y += self.vy
        if self.y < 0:
            self.y = 0
        if self.y + self.height > HEIGHT:
            self.y = HEIGHT - self.height

    def draw(self, surf, angle=0):
        if self.surface:
            rotated = pygame.transform.rotate(self.surface, angle)
            r = rotated.get_rect(center=(int(self.x + self.width/2), int(self.y + self.height/2)))
            surf.blit(rotated, r.topleft)
        else:
            s = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            pygame.draw.polygon(s, (100, 180, 255), [(0, self.height//2), (self.width-12, 6), (self.width-12, self.height-6)])
            pygame.draw.rect(s, (30, 70, 110), (self.width-22, self.height//2 - 6, 18, 12))
            rotated = pygame.transform.rotate(s, angle)
            r = rotated.get_rect(center=(int(self.x + self.width/2), int(self.y + self.height/2)))
            surf.blit(rotated, r.topleft)

class Asteroid:
    def __init__(self, speed_range):
        self.radius = random.randint(18, 48)
        self.x = WIDTH + random.randint(10, 300)
        self.y = random.randint(self.radius, HEIGHT - self.radius)
        self.speed = random.uniform(*speed_range)
        self.passed = False
        if asteroid_img:
            diameter = self.radius * 2
            self.image = pygame.transform.smoothscale(asteroid_img, (diameter, diameter))
        else:
            self.image = None

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.radius), int(self.y - self.radius), self.radius*2, self.radius*2)

    def update(self, dt=0):
        self.x -= self.speed

    def draw(self, surf):
        if self.image:
            surf.blit(self.image, (int(self.x - self.radius), int(self.y - self.radius)))
        else:
            # draw circle + craters
            pygame.draw.circle(surf, (140, 100, 70), (int(self.x), int(self.y)), self.radius)
            # craters
            c1 = (int(self.x - self.radius*0.3), int(self.y - self.radius*0.3))
            c2 = (int(self.x + self.radius*0.25), int(self.y - self.radius*0.1))
            pygame.draw.circle(surf, (120, 80, 60), c1, max(3, self.radius//6))
            pygame.draw.circle(surf, (120, 80, 60), c2, max(2, self.radius//8))

class Explosion:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.r = 6
        self.max_r = 72
        self.grow = 8
        self.done = False

    def update(self):
        self.r += self.grow
        if self.r >= self.max_r:
            self.done = True

    def draw(self, surf):
        alpha = max(0, 255 - int(255 * (self.r / self.max_r)))
        s = pygame.Surface((self.max_r*2, self.max_r*2), pygame.SRCALPHA)
        pygame.draw.circle(s, (255, 190, 60, alpha), (self.max_r, self.max_r), int(self.r))
        surf.blit(s, (self.x - self.max_r, self.y - self.max_r))

# ---------------- LEVEL GENERATION ----------------
def generate_levels(n=NUM_LEVELS):
    levels = []
    for _ in range(n):
        req = random.randint(MIN_OBS, MAX_OBS)
        spawn = round(random.uniform(0.6, 1.3), 2)
        min_sp = round(random.uniform(3.0, 5.0), 2)
        max_sp = round(random.uniform(min_sp + 1.5, min_sp + 4.0), 2)
        levels.append({"required": req, "spawn": spawn, "speed_range": (min_sp, max_sp)})
    return levels

# ---------------- UTIL ----------------
def draw_text_centered(surf, text, font, y, color=WHITE):
    r = font.render(text, True, color)
    surf.blit(r, (WIDTH//2 - r.get_width()//2, y))

def clamp(v,a,b):
    return max(a, min(b, v))

# ---------------- STATES ----------------
STATE_MENU = "menu"
STATE_PLAYING = "playing"
STATE_LANDING = "landing"
STATE_LEVEL_END = "level_end"
STATE_ENTER_INITIALS = "enter_initials"
STATE_SHOW_RECORDS = "show_records"
STATE_GAME_OVER = "game_over"

# ---------------- MAIN ----------------
def main():
    # load progress auto
    prog = load_progress()
    start_level = 0
    start_score = 0
    start_lives = 3
    if prog:
        try:
            start_level = int(prog.get("level_index", 0))
            start_score = int(prog.get("score", 0))
            start_lives = int(prog.get("lives", 3))
        except Exception:
            start_level, start_score, start_lives = 0,0,3

    levels = generate_levels(NUM_LEVELS)

    ship = Ship()
    ship.lives = start_lives
    ship.x = ship.base_x
    ship.y = HEIGHT // 2 - ship.height // 2

    obstacles = []
    explosions = []

    state = STATE_MENU
    running = True

    level_index = start_level if start_level < len(levels) else 0
    score = start_score
    obstacles_passed = 0
    spawn_timer = 0.0

    # landing (planet from right to fixed right border)
    planet_radius = 90
    planet_start_x = WIDTH + planet_radius + 20
    planet_target_x = WIDTH - planet_radius - 6
    planet_y = HEIGHT // 2
    landing_start_time = None
    landing_total = 2.5
    auto_control = False

    # final-record flow
    needs_initials = False
    candidate_score = 0
    entered_initials = ""

    show_instructions = True

    while running:
        dt = clock.tick(FPS) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                save_progress(level_index, score, ship.lives)
                running = False

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    save_progress(level_index, score, ship.lives)
                    running = False

            # state-specific input
            if state == STATE_MENU:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE:
                        # start/resume
                        ship = Ship()
                        ship.lives = start_lives
                        ship.x = ship.base_x
                        ship.y = HEIGHT // 2 - ship.height // 2
                        obstacles.clear()
                        explosions.clear()
                        obstacles_passed = 0
                        spawn_timer = 0.0
                        state = STATE_PLAYING
                    if event.key == pygame.K_i:
                        show_instructions = not show_instructions

            elif state == STATE_PLAYING:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_UP:
                        ship.vy = -ship.speed
                    if event.key == pygame.K_DOWN:
                        ship.vy = ship.speed
                if event.type == pygame.KEYUP:
                    if event.key in (pygame.K_UP, pygame.K_DOWN):
                        ship.vy = 0

            elif state == STATE_ENTER_INITIALS:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_BACKSPACE:
                        entered_initials = entered_initials[:-1]
                    elif event.key == pygame.K_RETURN:
                        if len(entered_initials) == 3:
                            insert_record(entered_initials.upper(), candidate_score)
                            clear_progress()
                            state = STATE_SHOW_RECORDS
                    else:
                        ch = event.unicode
                        if ch.isalpha() and len(entered_initials) < 3:
                            entered_initials += ch.upper()

            elif state == STATE_GAME_OVER:
                if event.type == pygame.KEYDOWN:
                    if needs_initials and event.key == pygame.K_RETURN:
                        # go to entering initials
                        entered_initials = ""
                        state = STATE_ENTER_INITIALS
                    elif not needs_initials and event.key == pygame.K_SPACE:
                        state = STATE_MENU
                    elif not needs_initials and event.key == pygame.K_RETURN:
                        # also accept ENTER to return
                        state = STATE_MENU
                    elif needs_initials and event.key == pygame.K_SPACE:
                        # also allow SPACE to go to initials
                        entered_initials = ""
                        state = STATE_ENTER_INITIALS

            elif state in (STATE_LEVEL_END, STATE_SHOW_RECORDS):
                if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                    if state == STATE_LEVEL_END:
                        level_index += 1
                        if level_index >= len(levels):
                            clear_progress()
                            state = STATE_SHOW_RECORDS
                        else:
                            # start next level, keep lives
                            ship = Ship()
                            ship.lives = ship.lives
                            ship.x = ship.base_x
                            ship.y = HEIGHT // 2 - ship.height // 2
                            obstacles.clear()
                            explosions.clear()
                            obstacles_passed = 0
                            spawn_timer = 0.0
                            save_progress(level_index, score, ship.lives)
                            state = STATE_PLAYING
                    elif state == STATE_SHOW_RECORDS:
                        prog = load_progress()
                        if prog:
                            try:
                                level_index = int(prog.get("level_index", 0))
                                score = int(prog.get("score", 0))
                                ship.lives = int(prog.get("lives", 3))
                            except:
                                level_index, score, ship.lives = 0,0,3
                        else:
                            level_index, score, ship.lives = 0,0,3
                        state = STATE_MENU

        # ---------- LOGIC ----------
        if state == STATE_MENU:
            screen.fill(BG)
            draw_text_centered(screen, "THE QUEST", BIG_FONT, 64, (200,230,255))
            draw_text_centered(screen, "La Tierra está moribunda. Busca un planeta habitable.", FONT, 140)
            draw_text_centered(screen, "Pulsa ESPACIO para jugar. Pulsa I para mostrar/ocultar instrucciones.", SMALL_FONT, 180)
            draw_text_centered(screen, "Controles: Flechas ARRIBA/ABAJO - ESC salir", SMALL_FONT, 210)

            if show_instructions:
                ins = [
                    "- Esquiva los asteroides que vienen desde la derecha.",
                    "- Si chocas, explotas y pierdes una vida (3 vidas totales).",
                    "- Para aterrizar en un planeta debes esquivar N asteroides (varía por nivel, 10-30).",
                    "- Al aterrizar la nave gira 180° y aterriza automáticamente; no puede chocar durante el aterrizaje.",
                    "- El juego guarda progreso automáticamente y lo carga al iniciar.",
                ]
                y0 = 250
                for i, line in enumerate(ins):
                    screen.blit(FONT.render(line, True, HUD_COLOR), (60, y0 + i*26))

            # show top records quick
            recs = load_records()
            screen.blit(FONT.render(f"Top {TOP_N}", True, HUD_COLOR), (WIDTH-260, 80))
            for i, r in enumerate(recs):
                screen.blit(SMALL_FONT.render(f"{i+1}. {r['initials']} - {r['score']}", True, HUD_COLOR), (WIDTH-260, 120 + i*26))

            # show auto-resume info
            prog = load_progress()
            if prog:
                txt = f"Progreso cargado automáticamente: Nivel {prog.get('level_index',0)+1}, Puntos {prog.get('score',0)}"
                screen.blit(SMALL_FONT.render(txt, True, (200,200,160)), (60, 200))

            pygame.display.flip()
            continue

        elif state == STATE_PLAYING:
            ship.update()
            cfg = levels[level_index]
            required = cfg["required"]
            spawn_int = cfg["spawn"]
            speed_range = cfg["speed_range"]

            spawn_timer += dt
            if spawn_timer >= spawn_int:
                spawn_timer = 0.0
                obstacles.append(Asteroid(speed_range))

            # update obstacles
            for ob in obstacles:
                ob.update(dt)

            # remove passed (off-left)
            remaining = []
            for ob in obstacles:
                if ob.rect.right < 0:
                    if not ob.passed:
                        ob.passed = True
                        score += 10
                        obstacles_passed += 1
                else:
                    remaining.append(ob)
            obstacles = remaining

            # collisions (only if not auto_control)
            if not auto_control:
                collided = None
                for ob in obstacles:
                    if ship.rect().colliderect(ob.rect):
                        collided = ob
                        break
                if collided:
                    explosions.append(Explosion(ship.x + ship.width//2, ship.y + ship.height//2))
                    ship.lives -= 1
                    ship.y = HEIGHT // 2 - ship.height // 2
                    ship.vy = 0
                    try:
                        obstacles.remove(collided)
                    except:
                        pass
                    save_progress(level_index, score, ship.lives)
                    if ship.lives <= 0:
                        # game over flow: show Game Over then possibly enter initials
                        candidate_score = score
                        needs_initials = qualifies_for_top(score)
                        state = STATE_GAME_OVER
                        # do not clear progress until after saving initials (if needed)

            # update explosions
            for ex in explosions:
                ex.update()
            explosions = [ex for ex in explosions if not ex.done]

            # check level completed
            if obstacles_passed >= required:
                landing_start_time = pygame.time.get_ticks()
                auto_control = True
                state = STATE_LANDING
                save_progress(level_index, score, ship.lives)

            # draw gameplay
            screen.fill((5,10,18))
            # stars
            for i in range(60):
                x = (i*37 + int(pygame.time.get_ticks()*0.01)) % WIDTH
                y = (i*13 + (i*7) % HEIGHT) % HEIGHT
                pygame.draw.circle(screen, (20,20,40), (x,y), 1)

            # ground/horizon
            pygame.draw.rect(screen, (12,36,50), (0, HEIGHT-80, WIDTH, 80))

            for ob in obstacles:
                ob.draw(screen)
            for ex in explosions:
                ex.draw(screen)

            ship.draw(screen)
            # HUD
            screen.blit(FONT.render(f"Vidas: {ship.lives}", True, HUD_COLOR), (10, 8))
            screen.blit(FONT.render(f"Puntuación: {score}", True, HUD_COLOR), (10, 34))
            screen.blit(FONT.render(f"Nivel: {level_index+1}/{len(levels)}", True, HUD_COLOR), (10, 60))
            need = max(0, required - obstacles_passed)
            screen.blit(FONT.render(f"Obstáculos para aterrizar: {need}", True, HUD_COLOR), (10, 86))

            pygame.display.flip()
            continue

        elif state == STATE_LANDING:
            t = (pygame.time.get_ticks() - landing_start_time) / 1000.0
            frac = clamp(t / landing_total, 0.0, 1.0)
            current_planet_x = planet_start_x - (planet_start_x - planet_target_x) * frac

            screen.fill((2,4,12))
            # planet draw
            if earth_img:
                surf = pygame.transform.smoothscale(earth_img, (planet_radius*2, planet_radius*2))
                rect = surf.get_rect(center=(int(current_planet_x), planet_y))
                screen.blit(surf, rect.topleft)
            else:
                pygame.draw.circle(screen, (40,120,180), (int(current_planet_x), planet_y), planet_radius)
                pygame.draw.circle(screen, (60,180,100), (int(current_planet_x)-18, planet_y-14), 18)
                pygame.draw.ellipse(screen, (30,140,60), (int(current_planet_x)-planet_radius//2, planet_y-10, 40, 26))
                pygame.draw.ellipse(screen, (30,140,60), (int(current_planet_x)+10, planet_y+10, 50, 30))

            # obstacles move (no collisions)
            for ob in obstacles:
                ob.update(dt)
                ob.draw(screen)

            # ship rotates and moves to landing point
            angle = int(180 * frac)
            landing_surface_x = int(current_planet_x - planet_radius * 0.62)
            target_ship_center_x = landing_surface_x - 8
            start_x = ship.base_x
            target_ship_x = target_ship_center_x - ship.width // 2
            ship.x = int(start_x + (target_ship_x - start_x) * frac)
            start_y = HEIGHT // 2 - ship.height // 2
            surface_top_y = int(planet_y - planet_radius - ship.height//2 + 18)
            ship.y = int(start_y + (surface_top_y - start_y) * frac)

            ship.draw(screen, angle=angle)

            for ex in explosions:
                ex.update()
                ex.draw(screen)
            explosions = [ex for ex in explosions if not ex.done]

            if frac >= 1.0:
                auto_control = False
                # clear obstacles
                obstacles.clear()
                explosions.clear()
                obstacles_passed = 0
                draw_text_centered(screen, "Pulsa ESPACIO para continuar", FONT, HEIGHT - 80, HUD_COLOR)
                pygame.display.flip()
                state = STATE_LEVEL_END
                # save progress as next level or clear if last
                if level_index + 1 < len(levels):
                    save_progress(level_index + 1, score, ship.lives)
                else:
                    clear_progress()
            else:
                pygame.display.flip()
            continue

        elif state == STATE_LEVEL_END:
            screen.fill((8,12,22))
            draw_text_centered(screen, f"¡Has aterrizado en el planeta! Nivel {level_index+1} completado", FONT, 140, HUD_COLOR)
            draw_text_centered(screen, "Pulsa ESPACIO para continuar", FONT, 180, HUD_COLOR)
            draw_text_centered(screen, f"Puntuación actual: {score}", FONT, 220, HUD_COLOR)
            recs = load_records()
            screen.blit(FONT.render(f"Top {TOP_N}", True, HUD_COLOR), (WIDTH-260, 80))
            for i, r in enumerate(recs):
                screen.blit(SMALL_FONT.render(f"{i+1}. {r['initials']} - {r['score']}", True, HUD_COLOR), (WIDTH-260, 120 + i*26))
            pygame.display.flip()
            continue

        elif state == STATE_GAME_OVER:
            screen.fill((20,6,6))
            draw_text_centered(screen, "GAME OVER", BIG_FONT, HEIGHT//2 - 90, (255,160,140))
            draw_text_centered(screen, f"Puntuación final: {score}", FONT, HEIGHT//2 - 30, (220,220,220))
            if needs_initials:
                draw_text_centered(screen, "¡Enhorabuena! Has entrado en el TOP 5.", FONT, HEIGHT//2 + 10, (240,220,120))
                draw_text_centered(screen, "Pulsa ENTER para introducir tus 3 iniciales", SMALL_FONT, HEIGHT//2 + 50, (200,200,200))
            else:
                draw_text_centered(screen, "Pulsa ESPACIO para volver al menú", SMALL_FONT, HEIGHT//2 + 10, (200,200,200))
            pygame.display.flip()
            continue

        elif state == STATE_ENTER_INITIALS:
            screen.fill((12,12,22))
            draw_text_centered(screen, "¡Nuevo récord! Introduce tus iniciales (3 letras)", FONT, 120, (255,220,120))
            draw_text_centered(screen, f"Puntuación: {candidate_score}", FONT, 160, HUD_COLOR)
            display = entered_initials + "_" * (3 - len(entered_initials))
            draw_text_centered(screen, display, BIG_FONT, 240, (200,200,200))
            draw_text_centered(screen, "Pulsa ENTER para guardar", SMALL_FONT, 320, HUD_COLOR)
            pygame.display.flip()
            continue

        elif state == STATE_SHOW_RECORDS:
            screen.fill((6,8,16))
            draw_text_centered(screen, f"RÉCORDS - TOP {TOP_N}", BIG_FONT, 40, (210,210,210))
            recs = load_records()
            y0 = 140
            for i, r in enumerate(recs):
                screen.blit(FONT.render(f"{i+1}. {r['initials']} - {r['score']}", True, HUD_COLOR), (WIDTH//2 - 100, y0 + i*36))
            draw_text_centered(screen, "Pulsa ESPACIO para volver al menú", FONT, HEIGHT-80, HUD_COLOR)
            pygame.display.flip()
            continue

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
