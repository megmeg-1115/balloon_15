# main.py
import os
import math
import random
import pygame
from pygame import Vector2

# ウィンドウが画面外に出ないよう中央に
os.environ["SDL_VIDEO_CENTERED"] = "1"

# ----------------------
# Config（サイズ少し小さめに調整）
# ----------------------
WIDTH, HEIGHT = 600, 660   # 以前より縦を低く
FPS = 60

BALLOON_MIN_R = 18
BALLOON_MAX_R = 36
BALLOON_MIN_V = 60
BALLOON_MAX_V = 140
WOBBLE_MAX_A = 18
WOBBLE_MAX_W = 2.5

ROUND_TIME = 60
START_SPAWN_MS = 700
MIN_SPAWN_MS = 280
SPAWN_ACCEL_EVERY = 10

SCORE_GOOD = 10
SCORE_BAD  = -25

# Colors
BG      = (248, 250, 255)
INK     = (30, 33, 41)
MUTED   = (100, 110, 130)
RED     = (230, 70, 70)

BALLOON_COLORS = [
    (92, 136, 218),   # blue
    (255, 190, 92),   # orange
    (172, 110, 243),  # purple
    (82, 207, 255),   # sky
    (255, 150, 200),  # pink
    (116, 215, 106),  # green
    (255, 235, 105),  # yellow
]

# ----------------------
# Balloon
# ----------------------
class Balloon:
    __slots__ = ("pos", "r", "vy", "ax", "w", "phase", "color", "is_bad", "popped")
    def __init__(self, x: float, y: float, r: float, vy: float, ax: float, w: float, color, is_bad: bool):
        self.pos = Vector2(x, y)
        self.r = r
        self.vy = -vy
        self.ax = ax
        self.w = w
        self.phase = random.random() * math.tau
        self.color = color
        self.is_bad = is_bad
        self.popped = False

    def update(self, dt: float):
        self.pos.y += self.vy * dt
        self.phase += self.w * dt
        wobble = math.sin(self.phase) * self.ax
        self.pos.x += wobble * dt

    def draw(self, surf: pygame.Surface):
        if self.popped:
            return
        # body
        pygame.draw.circle(surf, self.color, self.pos, self.r)
        # highlight
        hx = self.pos.x - self.r * 0.35
        hy = self.pos.y - self.r * 0.35
        pygame.draw.circle(surf, (255, 255, 255), (hx, hy), max(3, int(self.r * 0.22)))
        # string
        end = (self.pos.x, self.pos.y + self.r + 16)
        pygame.draw.line(surf, (180, 185, 205), (self.pos.x, self.pos.y + self.r*0.7), end, 2)

        # 🔻外枠は「赤（危険）」だけつける
        if self.is_bad:
            pygame.draw.circle(surf, (40, 40, 40), self.pos, self.r, 2)

    def contains_point(self, x, y) -> bool:
        return self.pos.distance_to((x, y)) <= self.r

    def offscreen(self) -> bool:
        return (self.pos.y + self.r) < -50 or self.pos.x < -80 or self.pos.x > WIDTH + 80

# ----------------------
# Helpers
# ----------------------
def draw_hud(surf, bigfont, font, time_left, score, state):
    if state == "RUN":
        # 上バーを2行ぶん確保（重なり時に2段表示）
        bar_h = 70
        pygame.draw.rect(surf, (235, 240, 250), (0, 0, WIDTH, bar_h))

        txt = font.render(f"Score: {score}", True, INK)
        tmr = font.render(f"Time: {time_left:02d}s", True, INK)
        hint = font.render("Click balloons! Avoid RED.", True, MUTED)

        # 左: スコア / 右: タイム
        left_x = 12
        right_x = WIDTH - tmr.get_width() - 12
        surf.blit(txt, (left_x, 12))
        surf.blit(tmr, (right_x, 12))

        # 真ん中ヒント。空き幅に入らなければ2行目へ
        usable = right_x - (left_x + txt.get_width()) - 24
        if hint.get_width() <= usable:
            # 1行に収まる
            surf.blit(hint, ((WIDTH - hint.get_width())//2, 12))
        else:
            # 2行目に回す
            surf.blit(hint, ((WIDTH - hint.get_width())//2, 36))

    elif state == "TITLE":
        title = bigfont.render("Balloon Pop", True, INK)
        sub   = font.render("Click balloons to score. DO NOT pop RED!", True, MUTED)
        press = font.render("Press SPACE to start", True, INK)
        surf.blit(title, center_blit(title, WIDTH, HEIGHT*0.34))
        surf.blit(sub,   center_blit(sub,   WIDTH, HEIGHT*0.34 + 54))
        surf.blit(press, center_blit(press, WIDTH, HEIGHT*0.34 + 104))

    elif state == "END":
        over  = bigfont.render("Time Up!", True, INK)
        sc    = font.render(f"Final Score: {score}", True, INK)
        tip   = font.render("R to Restart   /   ESC to Quit", True, MUTED)
        surf.blit(over, center_blit(over, WIDTH, HEIGHT*0.34))
        surf.blit(sc,   center_blit(sc,   WIDTH, HEIGHT*0.34 + 54))
        surf.blit(tip,  center_blit(tip,  WIDTH, HEIGHT*0.34 + 104))


def center_blit(text_surface, w, y):
    return ( (w - text_surface.get_width()) // 2, int(y) )

def spawn_balloon():
    x = random.uniform(50, WIDTH-50)
    y = HEIGHT + 40
    r = random.uniform(BALLOON_MIN_R, BALLOON_MAX_R)
    vy = random.uniform(BALLOON_MIN_V, BALLOON_MAX_V)
    ax = random.uniform(-WOBBLE_MAX_A, WOBBLE_MAX_A)
    w  = random.uniform(0.8, WOBBLE_MAX_W)
    is_bad = random.random() < 0.18
    color = RED if is_bad else random.choice(BALLOON_COLORS)
    return Balloon(x, y, r, vy, ax, w, color, is_bad)

def main():
    pygame.init()
    pygame.display.set_caption("Balloon Pop - Avoid Red")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    # フォントを一回り小さく
    def jp_font(size):
        path = pygame.font.match_font('meiryo,ms gothic,arial unicode ms,arial')
        return pygame.font.Font(path, size)
    FONT = jp_font(22)   # 26 → 22
    BIG  = jp_font(46)   # 56 → 46

    SPAWN = pygame.USEREVENT + 1
    TIMER = pygame.USEREVENT + 2

    state = "TITLE"
    balloons = []
    score = 0
    time_left = ROUND_TIME
    spawn_ms = START_SPAWN_MS
    flash_timer = 0.0

    def start_round():
        nonlocal balloons, score, time_left, spawn_ms, state, flash_timer
        balloons = []
        score = 0
        time_left = ROUND_TIME
        spawn_ms = START_SPAWN_MS
        flash_timer = 0.0
        state = "RUN"
        pygame.time.set_timer(SPAWN, spawn_ms)
        pygame.time.set_timer(TIMER, 1000)

    def end_round():
        nonlocal state
        state = "END"
        pygame.time.set_timer(SPAWN, 0)
        pygame.time.set_timer(TIMER, 0)

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    running = False
                if state == "TITLE" and e.key == pygame.K_SPACE:
                    start_round()
                elif state == "END" and e.key == pygame.K_r:
                    start_round()
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and state == "RUN":
                mx, my = e.pos
                hits = [(b.pos.distance_to((mx, my)), idx) for idx, b in enumerate(balloons) if not b.popped and b.contains_point(mx, my)]
                if hits:
                    _, idx = min(hits, key=lambda t: t[0])
                    b = balloons[idx]
                    b.popped = True
                    if b.is_bad:
                        score += SCORE_BAD
                        flash_timer = 0.18
                    else:
                        score += SCORE_GOOD

            elif e.type == SPAWN and state == "RUN":
                for _ in range(random.choice([1, 2, 2, 3])):
                    balloons.append(spawn_balloon())
            elif e.type == TIMER and state == "RUN":
                time_left -= 1
                elapsed = ROUND_TIME - time_left
                if elapsed > 0 and elapsed % SPAWN_ACCEL_EVERY == 0:
                    spawn_ms = max(MIN_SPAWN_MS, spawn_ms - 60)
                    pygame.time.set_timer(SPAWN, spawn_ms)
                if time_left <= 0:
                    end_round()

        if state == "RUN":
            for b in balloons:
                if not b.popped:
                    b.update(dt)
            balloons = [b for b in balloons if not b.offscreen() and not b.popped]
            if flash_timer > 0:
                flash_timer -= dt

        screen.fill(BG)

        if state == "RUN":
            for b in balloons:
                b.draw(screen)
            draw_hud(screen, BIG, FONT, time_left, score, "RUN")
            if flash_timer > 0:
                alpha = int(120 * (flash_timer / 0.18))
                overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                overlay.fill((255, 60, 60, alpha))
                screen.blit(overlay, (0, 0))
        elif state == "TITLE":
            _ghosts = 8
            random.seed(1)
            for i in range(_ghosts):
                x = 40 + i * (WIDTH-80) / (_ghosts-1)
                r = 14 + (i*7) % 20
                y = HEIGHT*0.72 + math.sin(pygame.time.get_ticks()/1000 + i)*18
                pygame.draw.circle(screen, (230, 236, 250), (int(x), int(y)), r, 0)
            draw_hud(screen, BIG, FONT, ROUND_TIME, 0, "TITLE")
        elif state == "END":
            draw_hud(screen, BIG, FONT, 0, score, "END")

        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
