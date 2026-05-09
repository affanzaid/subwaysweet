import pygame
import random
import sys
import math
from pygame import mixer

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False

# ── Initialize ──────────────────────────────────────────────────────────────
pygame.init()
mixer.init(frequency=22050, size=-16, channels=1, buffer=512)

# ── Constants ────────────────────────────────────────────────────────────────
SCREEN_WIDTH  = 1300
SCREEN_HEIGHT = 750
FPS           = 60
GRAVITY       = 0.5
JUMP_STRENGTH = -11
BASE_SPEED    = 5
SPAWN_DELAY   = 85

# ── Mehar Brand Colors ───────────────────────────────────────────────────────
MEHAR_GOLD    = (255, 215, 0)
MEHAR_RED     = (220, 20, 60)
MEHAR_GREEN   = (50, 205, 50)
MEHAR_PURPLE  = (147, 112, 219)
MEHAR_ORANGE  = (255, 140, 0)
MEHAR_CREAM   = (255, 253, 208)
MEHAR_BROWN   = (139, 69, 19)
MEHAR_DARK_RED= (180, 20, 30)

# ── Basic Colors ─────────────────────────────────────────────────────────────
WHITE  = (255, 255, 255)
BLACK  = (0,   0,   0)
RED    = (255, 0,   0)
GREEN  = (0,   255, 0)
BLUE   = (135, 206, 235)
BROWN  = (139, 69,  19)
YELLOW = (255, 255, 0)
ORANGE = (255, 165, 0)
PINK   = (255, 192, 203)
SKIN   = (255, 200, 150)

# ── Sound helpers ────────────────────────────────────────────────────────────
def make_tone(freq, duration, volume=0.35):
    if not HAS_NUMPY:
        return None
    try:
        sr  = 22050
        n   = int(sr * duration)
        t   = np.arange(n, dtype=np.float32)
        wave = (np.sin(2 * math.pi * freq * t / sr) * 32767 * volume).astype(np.int16)
        return pygame.sndarray.make_sound(wave)
    except Exception:
        return None

def make_fanfare():
    if not HAS_NUMPY:
        return None
    try:
        sr    = 22050
        notes = [523, 659, 784, 1047]
        nd    = int(sr * 0.22)
        total = nd * len(notes)
        buf   = np.zeros(total, dtype=np.int16)
        for i, f in enumerate(notes):
            t  = np.arange(nd, dtype=np.float32)
            env = np.linspace(1, 0, nd) ** 0.5
            wave = (np.sin(2 * math.pi * f * t / sr) * 32767 * 0.45 * env).astype(np.int16)
            buf[i*nd : i*nd+nd] += wave
        return pygame.sndarray.make_sound(buf)
    except Exception:
        return None

def make_victory_jingle():
    if not HAS_NUMPY:
        return None
    try:
        sr     = 22050
        melody = [523, 659, 784, 659, 784, 1047, 880, 1047]
        nd     = int(sr * 0.18)
        total  = nd * len(melody)
        buf    = np.zeros(total, dtype=np.int16)
        for i, f in enumerate(melody):
            t   = np.arange(nd, dtype=np.float32)
            env = np.linspace(1, 0, nd) ** 0.4
            wave = (np.sin(2 * math.pi * f * t / sr) * 32767 * 0.4 * env).astype(np.int16)
            buf[i*nd : i*nd+nd] += wave
        return pygame.sndarray.make_sound(buf)
    except Exception:
        return None

SOUND_EAT     = make_tone(880,  0.20)
SOUND_BOMB    = make_tone(220,  0.50)
SOUND_JUMP    = make_tone(660,  0.15)
SOUND_LEVELUP = make_fanfare()
SOUND_VICTORY = make_victory_jingle()


# ════════════════════════════════════════════════════════════════════════════
# Button
# ════════════════════════════════════════════════════════════════════════════
class Button:
    def __init__(self, x, y, w, h, text, color, hover_color):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.is_hovered = False

    def draw(self, screen, font):
        col = self.hover_color if self.is_hovered else self.color
        pygame.draw.rect(screen, col,        self.rect, border_radius=15)
        pygame.draw.rect(screen, MEHAR_GOLD, self.rect, 3, border_radius=15)
        surf = font.render(self.text, True, WHITE)
        screen.blit(surf, surf.get_rect(center=self.rect.center))

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.is_hovered = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and self.is_hovered:
            return True
        return False


# ════════════════════════════════════════════════════════════════════════════
# Sweet (collectible)
# ════════════════════════════════════════════════════════════════════════════
class Sweet:
    def __init__(self, x, y, sweet_type):
        self.x = x
        self.y = y
        self.sweet_type = sweet_type
        self.collected   = False
        self.float_offset = random.uniform(0, 6.28)
        self.rotation    = 0
        self.image       = self._make_image()
        self.rect        = self.image.get_rect(center=(x, y))

    def _make_image(self):
        surf = pygame.Surface((50, 50), pygame.SRCALPHA)
        if self.sweet_type == "Gulab Jamun":
            pygame.draw.circle(surf, (210,150,75), (25,25), 22)
            pygame.draw.circle(surf, (180,120,55), (25,25), 18)
            pygame.draw.ellipse(surf, (240,200,120), (18,18,14,10))
        elif self.sweet_type == "Barfi":
            pts = [(25,5),(45,25),(25,45),(5,25)]
            pygame.draw.polygon(surf, MEHAR_GOLD, pts)
            pygame.draw.polygon(surf, (255,200,0), [(25,8),(42,25),(25,42),(8,25)])
        elif self.sweet_type == "Jalebi":
            for i in range(3):
                pygame.draw.circle(surf, MEHAR_ORANGE, (25,25), 20-i*6, 3)
        elif self.sweet_type == "Rasgulla":
            pygame.draw.circle(surf, (255,255,240), (25,25), 22)
            pygame.draw.circle(surf, (255,250,230), (25,25), 19)
        elif self.sweet_type == "Ladoo":
            pygame.draw.circle(surf, (255,200,100), (25,25), 22)
            pygame.draw.circle(surf, (255,180,80),  (25,25), 19)
        return surf

    def update(self):
        self.float_offset += 0.1
        self.rotation = (self.rotation + 4) % 360
        if not self.collected:
            self.x -= BASE_SPEED
            self.rect.center = (self.x, self.y + math.sin(self.float_offset) * 4)

    def draw(self, screen):
        if not self.collected:
            rot = pygame.transform.rotate(self.image, self.rotation)
            screen.blit(rot, rot.get_rect(center=self.rect.center))

    def get_rect(self):
        return self.rect


# ════════════════════════════════════════════════════════════════════════════
# Bomb (obstacle – must be jumped over)
# ════════════════════════════════════════════════════════════════════════════
class Bomb:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.collected = False
        self.float_offset = random.uniform(0, 6.28)
        self.rotation = 0
        self.image = self._make_image()
        self.rect = self.image.get_rect(center=(x, y))

    def _make_image(self):
        surf = pygame.Surface((45, 55), pygame.SRCALPHA)
        pygame.draw.circle(surf, BLACK,      (22, 27), 20)
        pygame.draw.circle(surf, (50,50,50), (22, 27), 18)
        pygame.draw.line(surf, BROWN, (22, 7), (22, 1), 4)
        pygame.draw.circle(surf, RED, (22, -1), 5)
        pygame.draw.circle(surf, WHITE, (16, 23), 4)
        pygame.draw.circle(surf, WHITE, (28, 23), 4)
        pygame.draw.line(surf, WHITE, (18, 33), (26, 33), 2)
        return surf

    def update(self):
        self.float_offset += 0.1
        self.rotation = (self.rotation + 6) % 360
        if not self.collected:
            self.x -= BASE_SPEED
            self.rect.center = (self.x, self.y + math.sin(self.float_offset) * 4)

    def draw(self, screen):
        if not self.collected:
            rot = pygame.transform.rotate(self.image, self.rotation)
            screen.blit(rot, rot.get_rect(center=self.rect.center))

    def get_rect(self):
        return self.rect


# ════════════════════════════════════════════════════════════════════════════
# Character – Mehar uniform with walking animation
# ════════════════════════════════════════════════════════════════════════════
WALK_FRAMES = 16

class Character:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.vel_y = 0
        self.is_jumping = False
        self.walk_idx = 0
        self.frames = self._bake_frames()

    def _bake_frames(self):
        frames = []
        for i in range(WALK_FRAMES):
            phase = (2 * math.pi * i) / WALK_FRAMES
            frames.append(self._make_frame(phase))
        return frames

    def _make_frame(self, phase):
        surf = pygame.Surface((72, 100), pygame.SRCALPHA)
        swing = math.sin(phase) * 14
        sway  = math.sin(phase) * 8

        # Pants
        pygame.draw.polygon(surf, (200,165,0),
                            [(12,60),(28,60),(28+swing//3,82),(12+swing//3,82)])
        pygame.draw.rect(surf,   (220,185,0), (12+int(swing)//4,80,16,12), border_radius=4)
        pygame.draw.polygon(surf, (200,165,0),
                            [(38,60),(54,60),(54-swing//3,82),(38-swing//3,82)])
        pygame.draw.rect(surf,   (220,185,0), (38+int(swing)//4,80,16,12), border_radius=4)
        # Shoes
        pygame.draw.ellipse(surf, (55,30,5), (8 +int(swing)//4,89,24,10))
        pygame.draw.ellipse(surf, (55,30,5), (35-int(swing)//4,89,24,10))
        # Shirt (Mehar red)
        pygame.draw.rect(surf, MEHAR_RED, (10,32,52,32), border_radius=8)
        pygame.draw.polygon(surf, WHITE, [(24,32),(36,46),(48,32)])
        pygame.draw.polygon(surf, (230,230,230), [(26,32),(36,43),(46,32)])
        # Pocket badge
        pygame.draw.rect(surf, MEHAR_GOLD, (11,38,26,14), border_radius=3)
        f8 = pygame.font.Font(None,13)
        f10 = pygame.font.Font(None,11)
        surf.blit(f8.render("MEHAR",True,MEHAR_RED),(12,39))
        surf.blit(f10.render("SWEET",True,MEHAR_DARK_RED),(13,49))
        # Arms
        l_elbow = (6,  52 + int(sway))
        r_elbow = (66, 52 - int(sway))
        pygame.draw.line(surf, MEHAR_RED, (12,36), l_elbow, 11)
        pygame.draw.circle(surf, SKIN, l_elbow, 6)
        pygame.draw.line(surf, MEHAR_RED, (60,36), r_elbow, 11)
        pygame.draw.circle(surf, SKIN, r_elbow, 6)
        # Head & cap
        pygame.draw.circle(surf, SKIN, (36,18), 18)
        pygame.draw.arc(surf, MEHAR_RED, (18,3,36,22), 0, math.pi, 8)
        pygame.draw.rect(surf, MEHAR_RED,  (18,6,36,10))
        pygame.draw.rect(surf, MEHAR_GOLD, (18,13,36,4))
        pygame.draw.rect(surf, MEHAR_RED,  (14,15,46,4), border_radius=2)
        # Eyes
        pygame.draw.circle(surf, WHITE, (28,18), 5)
        pygame.draw.circle(surf, WHITE, (44,18), 5)
        pygame.draw.circle(surf, (60,30,0), (29,19), 3)
        pygame.draw.circle(surf, (60,30,0), (45,19), 3)
        pygame.draw.circle(surf, WHITE, (30,18), 1)
        pygame.draw.circle(surf, WHITE, (46,18), 1)
        # Eyebrows
        pygame.draw.arc(surf, (80,40,0), (22,10,12,7), 0, math.pi, 2)
        pygame.draw.arc(surf, (80,40,0), (38,10,12,7), 0, math.pi, 2)
        # Smile
        pygame.draw.arc(surf, (160,90,40), (26,23,20,10), math.pi, 2*math.pi, 2)
        return surf

    def jump(self):
        if not self.is_jumping:
            self.vel_y = JUMP_STRENGTH
            self.is_jumping = True
            if SOUND_JUMP:
                SOUND_JUMP.play()

    def update(self):
        self.vel_y += GRAVITY
        self.y += self.vel_y
        ground = SCREEN_HEIGHT - 150
        if self.y >= ground:
            self.y = ground
            self.is_jumping = False
            self.vel_y = 0
        if not self.is_jumping:
            self.walk_idx = (self.walk_idx + 1) % WALK_FRAMES

    def draw(self, screen):
        frame = self.frames[self.walk_idx]
        screen.blit(frame, (self.x, self.y))
        # shadow
        sh = pygame.Surface((52,12), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0,0,0,80), (0,0,52,12))
        screen.blit(sh, (self.x+10, SCREEN_HEIGHT-138))

    def get_rect(self):
        return pygame.Rect(self.x+14, self.y+32, 44, 48)


# ════════════════════════════════════════════════════════════════════════════
# Hurdle (barrier) – deadly if not jumped
# ════════════════════════════════════════════════════════════════════════════
class Hurdle:
    def __init__(self, x, y, level):
        self.x = x
        self.y = y
        self.level = level
        self.image = self._make_image()
        self.rect = self.image.get_rect(topleft=(x, y))

    def _make_image(self):
        surf = pygame.Surface((45,55), pygame.SRCALPHA)
        shade = min(255, 139 + self.level * 2)
        col = (shade, 69, 19)
        pygame.draw.rect(surf, col, (5,10,35,45))
        pygame.draw.rect(surf, (101,67,33), (8,12,29,41))
        n = min(5, 3 + self.level // 10)
        for i in range(n):
            yp = 20 + i * (40 // n)
            pygame.draw.line(surf, YELLOW, (8,yp), (42,yp+4), 3)
        lbl = pygame.font.Font(None,15).render(f"L{self.level}", True, WHITE)
        surf.blit(lbl, (15,25))
        return surf

    def update(self):
        self.x -= BASE_SPEED
        self.rect.topleft = (self.x, self.y)

    def draw(self, screen):
        screen.blit(self.image, (self.x, self.y))

    def get_rect(self):
        return self.rect


# ════════════════════════════════════════════════════════════════════════════
# Notification (HUD pop‑up)
# ════════════════════════════════════════════════════════════════════════════
class Notification:
    def __init__(self, text, color, duration):
        self.text = text
        self.color = color
        self.timer = int(duration * FPS)
        self.max_timer = self.timer
        self.alpha = 255

    def update(self):
        self.timer -= 1
        if self.timer < FPS * 0.5:
            self.alpha = int(255 * self.timer / (FPS * 0.5))
        return self.timer > 0

    def draw(self, screen, font, _big_font):
        W, H = 620, 78
        bg = pygame.Surface((W, H))
        bg.set_alpha(min(220, self.alpha))
        bg.fill(MEHAR_RED)
        pygame.draw.rect(bg, MEHAR_GOLD, bg.get_rect(), 3, border_radius=15)
        x = SCREEN_WIDTH // 2 - W // 2
        y = int(100 + math.sin(self.timer * 0.1) * 5)
        screen.blit(bg, (x, y))
        rendered = font.render(self.text, True, self.color)
        screen.blit(rendered, rendered.get_rect(center=(SCREEN_WIDTH//2, y+H//2)))


# ════════════════════════════════════════════════════════════════════════════
# Mehar Poster (background decoration)
# ════════════════════════════════════════════════════════════════════════════
class MeharPoster:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.image = self._make()
        self.rect = self.image.get_rect(topleft=(x, y))

    def _make(self):
        surf = pygame.Surface((120,80), pygame.SRCALPHA)
        pygame.draw.rect(surf, MEHAR_GOLD, (0,0,120,80), border_radius=10)
        pygame.draw.rect(surf, MEHAR_RED,  (5,5,110,70), border_radius=8)
        f1 = pygame.font.Font(None,22)
        f2 = pygame.font.Font(None,16)
        surf.blit(f1.render("MEHAR", True, MEHAR_GOLD), (25,15))
        surf.blit(f2.render("SWEET BAKERS", True, WHITE), (15,40))
        surf.blit(f2.render("Est. 1950", True, MEHAR_CREAM), (20,58))
        return surf

    def draw(self, screen):
        screen.blit(self.image, (self.x, self.y))


# ════════════════════════════════════════════════════════════════════════════
# Level‑complete celebration overlay
# ════════════════════════════════════════════════════════════════════════════
class LevelCompleteOverlay:
    DURATION = 3.0

    def __init__(self, level, screen_w, screen_h, big_font, title_font, normal_font, small_font):
        self.level = level
        self.W, self.H = screen_w, screen_h
        self.big_font = big_font
        self.title_font = title_font
        self.normal_font = normal_font
        self.small_font = small_font
        self.timer = int(self.DURATION * FPS)
        self.max_timer = self.timer
        self.particles = []
        self._spawn_burst()

    def _spawn_burst(self):
        colors = [MEHAR_GOLD, MEHAR_RED, MEHAR_GREEN, WHITE, YELLOW, MEHAR_ORANGE]
        for _ in range(80):
            self.particles.append({
                'x': random.randint(100, self.W-100),
                'y': random.randint(100, self.H-200),
                'vx': random.uniform(-5,5),
                'vy': random.uniform(-8,-2),
                'color': random.choice(colors),
                'life': random.randint(60,140),
                'max_life': 140,
                'size': random.randint(4,10)
            })

    def update(self):
        self.timer -= 1
        for p in self.particles:
            p['x'] += p['vx']
            p['y'] += p['vy']
            p['vy'] += 0.25
            p['life'] -= 1
        self.particles = [p for p in self.particles if p['life'] > 0]
        return self.timer > 0

    def draw(self, screen):
        # semi‑transparent overlay
        prog = 1 - self.timer / self.max_timer
        alpha = int(min(190, prog * 600))
        ov = pygame.Surface((self.W, self.H))
        ov.set_alpha(alpha)
        ov.fill((10,0,20))
        screen.blit(ov, (0,0))
        # confetti
        for p in self.particles:
            a = max(0, int(255 * p['life'] / p['max_life']))
            col = tuple(min(255,c) for c in p['color'])
            pygame.draw.circle(screen, col, (int(p['x']), int(p['y'])), p['size'])
        # central card
        CW, CH = 820, 300
        cx = self.W//2 - CW//2
        cy = self.H//2 - CH//2
        card = pygame.Surface((CW,CH))
        card.fill(MEHAR_RED)
        pygame.draw.rect(card, MEHAR_GOLD, card.get_rect(), 6, border_radius=20)
        screen.blit(card, (cx, cy))
        # orbiting stars
        t = pygame.time.get_ticks() / 1000
        for i in range(8):
            angle = i*(math.pi/4) + t*1.5
            r = 190
            sx = int(self.W//2 + math.cos(angle)*r)
            sy = int(self.H//2 + math.sin(angle)*r)
            pygame.draw.circle(screen, MEHAR_GOLD, (sx, sy), 6)
        # texts
        pulse = 1 + 0.08 * math.sin(t*6)
        heading = self.title_font.render(f"LEVEL {self.level} COMPLETE!", True, MEHAR_GOLD)
        scaled = pygame.transform.rotozoom(heading, 0, pulse)
        screen.blit(scaled, scaled.get_rect(center=(self.W//2, cy+60)))
        y_off = cy+130
        for line in ["🎉 CONGRATULATIONS! 🎉", "🍰 Mehar Sweet Bakers Applauds You! 🍰"]:
            surf = self.normal_font.render(line, True, WHITE)
            screen.blit(surf, surf.get_rect(center=(self.W//2, y_off)))
            y_off += 42
        # countdown bar
        frac = self.timer / self.max_timer
        bx, by = cx+40, cy+CH-40
        bw, bh = CW-80, 16
        pygame.draw.rect(screen, (80,30,10), (bx,by,bw,bh), border_radius=8)
        pygame.draw.rect(screen, MEHAR_GOLD, (bx,by,int(bw*frac),bh), border_radius=8)
        hint = self.small_font.render("Press SPACE to skip", True, MEHAR_CREAM)
        screen.blit(hint, hint.get_rect(center=(self.W//2, by+26)))


# ════════════════════════════════════════════════════════════════════════════
# Main Game
# ════════════════════════════════════════════════════════════════════════════
class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Mehar Sweet Bakers – Subway Sweets")
        self.clock = pygame.time.Clock()

        self.title_font  = pygame.font.Font(None, 90)
        self.big_font    = pygame.font.Font(None, 52)
        self.normal_font = pygame.font.Font(None, 38)
        self.small_font  = pygame.font.Font(None, 28)

        self.state = "MENU"
        self.current_level = 1
        self.jumps_per_lvl = {lvl: lvl * 10 for lvl in range(1,101)}
        self.jumps_in_lvl  = 0
        self.total_sweets  = 0
        self.completed     = []

        self.character = None
        self.hurdles   = []
        self.sweets    = []
        self.bombs     = []
        self.particles = []
        self.notifications = []
        self.posters   = []
        self.lvl_overlay = None

        cx = SCREEN_WIDTH // 2
        self.start_btn   = Button(cx-120, SCREEN_HEIGHT//2+100, 240,60, "START BAKING", MEHAR_GREEN, (0,200,0))
        self.quit_btn    = Button(cx-120, SCREEN_HEIGHT//2+180, 240,60, "QUIT",         MEHAR_RED,    (200,0,0))
        self.restart_btn = Button(cx-120, SCREEN_HEIGHT//2+120, 240,60, "PLAY AGAIN",   MEHAR_GREEN,  (0,200,0))

        self.spawn_timer = 0
        self.lvl_effect  = 0
        self.victory_played = False

        self._build_background()
        self._build_posters()
        self.reset_game()

    def _build_background(self):
        bg = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        for y in range(SCREEN_HEIGHT - 120):
            r = int(135 - 50 * (y / (SCREEN_HEIGHT-120)))
            g = int(206 - 40 * (y / (SCREEN_HEIGHT-120)))
            b = int(235 - 30 * (y / (SCREEN_HEIGHT-120)))
            pygame.draw.line(bg, (r,g,b), (0,y), (SCREEN_WIDTH,y))
        pygame.draw.circle(bg, MEHAR_GOLD, (SCREEN_WIDTH-100,100), 55)
        pygame.draw.circle(bg, YELLOW, (SCREEN_WIDTH-100,100), 48)
        for cx,cy in [(100,80),(400,120),(700,60),(950,100),(500,150)]:
            pygame.draw.ellipse(bg, WHITE, (cx,cy,120,60))
            pygame.draw.ellipse(bg, WHITE, (cx+50,cy-25,90,60))
            pygame.draw.ellipse(bg, WHITE, (cx+80,cy,100,60))
        pygame.draw.rect(bg, (34,139,34), (0, SCREEN_HEIGHT-120, SCREEN_WIDTH,120))
        pygame.draw.rect(bg, MEHAR_BROWN, (0, SCREEN_HEIGHT-120, SCREEN_WIDTH,10))
        for i in range(0, SCREEN_WIDTH, 40):
            pygame.draw.line(bg, (50,180,50), (i,SCREEN_HEIGHT-120), (i+15,SCREEN_HEIGHT-140),3)
        for i in range(0, SCREEN_WIDTH, 300):
            r = pygame.Rect(i+50, SCREEN_HEIGHT-105, 200,35)
            pygame.draw.rect(bg, MEHAR_GOLD, r, border_radius=8)
            pygame.draw.rect(bg, MEHAR_RED,  r, 2, border_radius=8)
            bg.blit(self.small_font.render("MEHAR SWEET BAKERS", True, MEHAR_RED), (i+55, SCREEN_HEIGHT-97))
        self.background = bg

    def _build_posters(self):
        for x,y in [(50,100),(200,150),(350,80),(500,120),(650,90),(800,130),(950,70),(1100,110)]:
            self.posters.append(MeharPoster(x,y))

    def reset_game(self):
        self.character = Character(100, SCREEN_HEIGHT-180)
        self.hurdles.clear()
        self.sweets.clear()
        self.bombs.clear()
        self.particles.clear()
        self.notifications.clear()
        self.lvl_overlay = None
        self.current_level = 1
        self.jumps_in_lvl  = 0
        self.total_sweets  = 0
        self.completed.clear()
        self.spawn_timer = 0
        self.lvl_effect  = 0
        self.victory_played = False

    def notify(self, text, color, dur=2):
        self.notifications.append(Notification(text, color, dur))

    def show_mehar_msg(self, kind):
        if kind == "good_job":
            msgs = ["👏 MEHAR SAYS: GOOD JOB!","🍪 PERFECT JUMP!","🎯 SWEET MOVE!","✨ DELICIOUS!"]
            self.notify(random.choice(msgs), MEHAR_GREEN, 1.5)
        elif kind == "victory":
            msgs = ["🏆 GRAND CHAMPION! ALL 100 LEVELS DONE!","🎉 YOU ARE THE SWEET MASTER!","⭐ LEGENDARY ACHIEVEMENT!"]
            self.notify(random.choice(msgs), MEHAR_GOLD, 3)

    def burst(self, x, y, color):
        for _ in range(22):
            self.particles.append({
                'x':x, 'y':y,
                'vx':random.uniform(-4,4), 'vy':random.uniform(-7,-2),
                'life':40, 'color':color, 'size':random.randint(3,7)
            })

    def _update_particles(self):
        for p in self.particles[:]:
            p['x'] += p['vx']; p['y'] += p['vy']
            p['vy'] += 0.3;     p['life'] -= 1.5
            if p['life'] <= 0:  self.particles.remove(p)

    def _draw_particles(self):
        for p in self.particles:
            a = p['life'] / 40
            col = tuple(int(c*a) for c in p['color'])
            pygame.draw.circle(self.screen, col, (int(p['x']), int(p['y'])), p['size'])

    def _level_up(self):
        if self.current_level not in self.completed:
            self.completed.append(self.current_level)
        self.lvl_overlay = LevelCompleteOverlay(
            self.current_level,
            SCREEN_WIDTH, SCREEN_HEIGHT,
            self.big_font, self.title_font, self.normal_font, self.small_font
        )
        self.state = "LEVEL_COMPLETE"
        if SOUND_LEVELUP:
            SOUND_LEVELUP.play()
        self.burst(SCREEN_WIDTH//2, SCREEN_HEIGHT//2, MEHAR_GOLD)
        self.lvl_effect = 35
        self.current_level += 1
        self.jumps_in_lvl = 0
        if self.current_level > 100:
            pass  # transition later

    def _update_game(self):
        self.character.update()

        for h in self.hurdles[:]:
            h.update()
            if h.x < -60: self.hurdles.remove(h)
        for s in self.sweets[:]:
            s.update()
            if s.x < -60: self.sweets.remove(s)
        for b in self.bombs[:]:
            b.update()
            if b.x < -60: self.bombs.remove(b)

        self._update_particles()
        for n in self.notifications[:]:
            if not n.update(): self.notifications.remove(n)
        if self.lvl_effect > 0:
            self.lvl_effect -= 1

        # spawning
        self.spawn_timer += 1
        delay = max(50, SPAWN_DELAY - self.current_level//5)
        if self.spawn_timer > delay:
            self.spawn_timer = 0
            if random.random() < 0.30 + self.current_level/300 and len(self.hurdles) < 4:
                self.hurdles.append(Hurdle(SCREEN_WIDTH, SCREEN_HEIGHT-175, self.current_level))
            if random.random() < 0.35 and len(self.sweets) < 5:
                types = ["Gulab Jamun","Barfi","Jalebi","Rasgulla","Ladoo"]
                self.sweets.append(Sweet(SCREEN_WIDTH, random.randint(SCREEN_HEIGHT-230,SCREEN_HEIGHT-170), random.choice(types)))
            if random.random() < 0.20 and len(self.bombs) < 2:
                self.bombs.append(Bomb(SCREEN_WIDTH, random.randint(SCREEN_HEIGHT-230,SCREEN_HEIGHT-170)))

        cr = self.character.get_rect()

        # Hurdles (deadly)
        for h in self.hurdles[:]:
            if cr.colliderect(h.get_rect()):
                if self.character.is_jumping:
                    self.hurdles.remove(h)
                    self.jumps_in_lvl += 1
                    self.total_sweets += 1
                    self.burst(self.character.x+30, self.character.y+30, MEHAR_GOLD)
                    if random.random() < 0.15:
                        self.show_mehar_msg("good_job")
                    if self.jumps_in_lvl >= self.jumps_per_lvl[self.current_level]:
                        self._level_up()
                        return
                else:
                    self.state = "GAMEOVER"
                    self.burst(self.character.x+30, self.character.y+30, RED)
                    self.notify("GAME OVER!  Press R to restart", RED, 3)
                    return

        # Sweets
        for s in self.sweets[:]:
            if cr.colliderect(s.get_rect()):
                self.sweets.remove(s)
                self.burst(s.x, s.y, MEHAR_GOLD)
                self.notify(f"Yummy {s.sweet_type}! +1 Sweet", MEHAR_GREEN, 0.8)
                if SOUND_EAT: SOUND_EAT.play()

        # Bombs – must be jumped over, otherwise penalty
        for b in self.bombs[:]:
            if cr.colliderect(b.get_rect()):
                if self.character.is_jumping:
                    # successfully jumped over bomb -> safe
                    self.bombs.remove(b)
                    self.burst(b.x, b.y, MEHAR_GOLD)
                    self.notify("💨 Jumped over bomb! Safe!", MEHAR_GREEN, 0.8)
                else:
                    # not jumping -> penalty
                    self.bombs.remove(b)
                    self.burst(b.x, b.y, RED)
                    self.notify("💣 BOOM! -5 Sweets!", RED, 1.5)
                    if SOUND_BOMB: SOUND_BOMB.play()
                    self.total_sweets = max(0, self.total_sweets - 5)
                    self.jumps_in_lvl = max(0, self.jumps_in_lvl - 5)

    def _draw_branding(self):
        logo = pygame.Rect(SCREEN_WIDTH-250, 15, 230, 70)
        pygame.draw.rect(self.screen, MEHAR_RED,  logo, border_radius=15)
        pygame.draw.rect(self.screen, MEHAR_GOLD, logo, 3, border_radius=15)
        self.screen.blit(self.big_font.render("MEHAR",        True, MEHAR_GOLD), (SCREEN_WIDTH-240, 20))
        self.screen.blit(self.normal_font.render("SWEET BAKERS", True, WHITE),  (SCREEN_WIDTH-235, 55))
        badge = pygame.Rect(SCREEN_WIDTH-250, 90, 230, 25)
        pygame.draw.rect(self.screen, MEHAR_GOLD, badge, border_radius=5)
        self.screen.blit(self.small_font.render("🍰 Since 1950 🍰", True, MEHAR_RED), (SCREEN_WIDTH-240, 92))

    def _draw_hud(self):
        needed = self.jumps_per_lvl[min(self.current_level, 100)]
        panel = pygame.Surface((320,120)); panel.set_alpha(210); panel.fill(BLACK)
        self.screen.blit(panel, (SCREEN_WIDTH-330,10))
        self.screen.blit(self.big_font.render(f"LEVEL {self.current_level}", True, MEHAR_GOLD), (SCREEN_WIDTH-310,15))
        lock = "✓" if self.current_level-1 in self.completed else "🔒"
        self.screen.blit(self.small_font.render(f"{lock} Jump to complete", True, YELLOW), (SCREEN_WIDTH-310,65))
        self.screen.blit(self.normal_font.render(f"Progress: {self.jumps_in_lvl}/{needed}", True, WHITE), (SCREEN_WIDTH-310,95))
        bx, by = SCREEN_WIDTH-325, 118
        pygame.draw.rect(self.screen, RED, (bx,by,305,14), border_radius=5)
        fill = int(min(1, self.jumps_in_lvl/needed) * 305)
        pygame.draw.rect(self.screen, MEHAR_GREEN, (bx,by,fill,14), border_radius=5)

        sc_panel = pygame.Surface((280,55)); sc_panel.set_alpha(210); sc_panel.fill(BLACK)
        self.screen.blit(sc_panel, (10,10))
        self.screen.blit(self.normal_font.render(f"Total Sweets: {self.total_sweets}", True, MEHAR_GOLD), (20,18))
        self.screen.blit(self.small_font.render(f"Completed: {len(self.completed)}/100 levels", True, WHITE), (20,46))

    def _draw_base(self):
        self.screen.blit(self.background, (0,0))
        for h in self.hurdles: h.draw(self.screen)
        for s in self.sweets:  s.draw(self.screen)
        for b in self.bombs:   b.draw(self.screen)
        for p in self.posters: p.draw(self.screen)
        self._draw_particles()
        self.character.draw(self.screen)
        if self.lvl_effect > 0:
            fl = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            fl.set_alpha(min(100, self.lvl_effect*3))
            fl.fill(MEHAR_GOLD)
            self.screen.blit(fl, (0,0))

    def _draw_menu(self):
        self.screen.blit(self.background, (0,0))
        for p in self.posters: p.draw(self.screen)
        for s in self.sweets:  s.draw(self.screen)

        bg = pygame.Surface((920,185)); bg.set_alpha(205); bg.fill(MEHAR_RED)
        self.screen.blit(bg, (SCREEN_WIDTH//2-460,48))
        pygame.draw.rect(self.screen, MEHAR_GOLD, (SCREEN_WIDTH//2-460,48,920,185), 5, border_radius=20)
        for surf, y in [
            (self.title_font.render("MEHAR SWEET BAKERS",        True, MEHAR_GOLD), 98),
            (self.big_font.render("Subway Sweets Adventure",      True, WHITE),      162),
            (self.normal_font.render("Est. 1950 – Taste of Happiness", True, MEHAR_CREAM), 210),
        ]:
            self.screen.blit(surf, surf.get_rect(center=(SCREEN_WIDTH//2, y)))

        info = [
            ("🍬 COLLECT SWEETS – JUMP OVER BOMBS & HURDLES! 🍬", WHITE),
            ("🎯 BARRIERS = DEATH / BOMBS = PENALTY",             WHITE),
            (f"📊 LEVEL {self.current_level}/100   🍭 SWEETS: {self.total_sweets}", MEHAR_GOLD),
            ("", None),
            ("⭐ CONTROLS:", MEHAR_GOLD),
            ("SPACE / UP – Jump    R – Restart    Q – Quit", WHITE),
        ]
        y = 280
        for text, col in info:
            if col is None: y += 20; continue
            font = self.big_font if "CONTROLS" in text else self.normal_font
            self.screen.blit(font.render(text, True, col), (SCREEN_WIDTH//2-310, y))
            y += 42

        self.start_btn.draw(self.screen, self.big_font)
        self.quit_btn.draw(self.screen, self.big_font)

        footer = pygame.Surface((SCREEN_WIDTH,50)); footer.set_alpha(200); footer.fill(MEHAR_RED)
        self.screen.blit(footer, (0, SCREEN_HEIGHT-50))
        self.screen.blit(self.small_font.render("© 2025 Mehar Sweet Bakers | Quality Since 1950", True, MEHAR_GOLD), (SCREEN_WIDTH//2-290, SCREEN_HEIGHT-42))
        self.screen.blit(self.small_font.render("Premium Quality Sweets – Taste the Tradition",   True, WHITE),       (SCREEN_WIDTH//2-265, SCREEN_HEIGHT-25))

    def _draw_gameover(self):
        ov = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)); ov.set_alpha(200); ov.fill(BLACK)
        self.screen.blit(ov, (0,0))
        cx = SCREEN_WIDTH//2
        for surf, y in [
            (self.title_font.render("GAME OVER!", True, RED),         SCREEN_HEIGHT//2-150),
            (self.big_font.render(f"You reached Level {self.current_level}", True, WHITE), SCREEN_HEIGHT//2-60),
            (self.big_font.render(f"Total Sweets: {self.total_sweets}", True, MEHAR_GOLD), SCREEN_HEIGHT//2),
            (self.normal_font.render(f"Completed: {len(self.completed)}/100 levels", True, MEHAR_GREEN), SCREEN_HEIGHT//2+55),
        ]:
            self.screen.blit(surf, surf.get_rect(center=(cx, y)))
        self.restart_btn.draw(self.screen, self.big_font)
        msg = self.normal_font.render("Mehar Sweet Bakers invites you to try again!", True, MEHAR_GOLD)
        self.screen.blit(msg, msg.get_rect(center=(cx, SCREEN_HEIGHT//2+210)))

    def _draw_victory(self):
        ov = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)); ov.set_alpha(200); ov.fill(MEHAR_PURPLE)
        self.screen.blit(ov, (0,0))
        for _ in range(35):
            pygame.draw.circle(self.screen, random.choice([MEHAR_GOLD,MEHAR_RED,MEHAR_GREEN]),
                               (random.randint(50,SCREEN_WIDTH-50), random.randint(50,SCREEN_HEIGHT-100)),
                               random.randint(3,9))
        cx = SCREEN_WIDTH//2
        for surf, y in [
            (self.title_font.render("🏆 MEGA VICTORY! 🏆", True, MEHAR_GOLD), SCREEN_HEIGHT//2-180),
            (self.big_font.render("You Completed ALL 100 Levels!", True, WHITE), SCREEN_HEIGHT//2-80),
            (self.big_font.render(f"Total Sweets: {self.total_sweets}", True, MEHAR_GOLD), SCREEN_HEIGHT//2-20),
        ]:
            self.screen.blit(surf, surf.get_rect(center=(cx, y)))
        prize = pygame.Surface((1000,230)); prize.set_alpha(235); prize.fill(MEHAR_GOLD)
        self.screen.blit(prize, (cx-500, SCREEN_HEIGHT//2+40))
        pygame.draw.rect(self.screen, MEHAR_RED, (cx-500,SCREEN_HEIGHT//2+40,1000,230), 5, border_radius=15)
        for surf, y in [
            (self.title_font.render("🏆 MEHAR SWEET BAKERS 🏆",                       True, MEHAR_RED),    SCREEN_HEIGHT//2+60),
            (self.big_font.render("GRAND SWEET MASTER CHAMPION!",                      True, MEHAR_RED),    SCREEN_HEIGHT//2+120),
            (self.normal_font.render("You have mastered the art of sweet collecting!", True, MEHAR_PURPLE), SCREEN_HEIGHT//2+168),
            (self.normal_font.render("Claim your GRAND PRIZE at any Mehar outlet!",    True, MEHAR_PURPLE), SCREEN_HEIGHT//2+208),
            (self.small_font.render("Present this screen at Mehar Sweet Bakers for your reward!", True, MEHAR_BROWN), SCREEN_HEIGHT//2+245),
        ]:
            self.screen.blit(surf, surf.get_rect(center=(cx, y)))
        self.restart_btn.draw(self.screen, self.big_font)

    def run(self):
        running = True
        while running:
            # events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_q:
                        running = False
                    elif event.key == pygame.K_r:
                        self.reset_game()
                        self.state = "PLAYING"
                    elif self.state == "PLAYING" and event.key in (pygame.K_SPACE, pygame.K_UP):
                        self.character.jump()
                    elif self.state == "LEVEL_COMPLETE" and event.key == pygame.K_SPACE:
                        self.lvl_overlay = None
                        if self.current_level > 100:
                            self.state = "VICTORY"
                            if not self.victory_played and SOUND_VICTORY:
                                SOUND_VICTORY.play()
                                self.victory_played = True
                            self.show_mehar_msg("victory")
                        else:
                            self.state = "PLAYING"
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if self.state == "MENU":
                        if self.start_btn.handle_event(event):
                            self.reset_game(); self.state = "PLAYING"
                        elif self.quit_btn.handle_event(event):
                            running = False
                    elif self.state in ("GAMEOVER","VICTORY") and self.restart_btn.handle_event(event):
                        self.reset_game(); self.state = "PLAYING"
                elif event.type == pygame.MOUSEMOTION:
                    if self.state == "MENU":
                        self.start_btn.handle_event(event)
                        self.quit_btn.handle_event(event)
                    elif self.state in ("GAMEOVER","VICTORY"):
                        self.restart_btn.handle_event(event)

            # menu sweets
            if self.state == "MENU":
                if random.random() < 0.02 and len(self.sweets) < 10:
                    types = ["Gulab Jamun","Barfi","Jalebi","Rasgulla","Ladoo"]
                    self.sweets.append(Sweet(SCREEN_WIDTH, random.randint(100,SCREEN_HEIGHT-200), random.choice(types)))
                for s in self.sweets[:]:
                    s.update()
                    if s.x < -60: self.sweets.remove(s)

            # gameplay
            if self.state == "PLAYING":
                self._update_game()

            elif self.state == "LEVEL_COMPLETE" and self.lvl_overlay:
                if not self.lvl_overlay.update():
                    self.lvl_overlay = None
                    if self.current_level > 100:
                        self.state = "VICTORY"
                        if not self.victory_played and SOUND_VICTORY:
                            SOUND_VICTORY.play()
                            self.victory_played = True
                        self.show_mehar_msg("victory")
                    else:
                        self.state = "PLAYING"

            # drawing
            if self.state == "MENU":
                self._draw_menu()
            elif self.state in ("PLAYING","GAMEOVER","VICTORY","LEVEL_COMPLETE"):
                self._draw_base()
                self._draw_branding()
                self._draw_hud()
                for n in self.notifications:
                    n.draw(self.screen, self.normal_font, self.big_font)
                if self.state == "GAMEOVER":
                    self._draw_gameover()
                elif self.state == "VICTORY":
                    self._draw_victory()
                elif self.state == "LEVEL_COMPLETE" and self.lvl_overlay:
                    self.lvl_overlay.draw(self.screen)

            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    game = Game()
    game.run()