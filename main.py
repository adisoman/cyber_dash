# main.py
#!/usr/bin/env python3
import pygame, sys, math, random

from theme import WIDTH, HEIGHT, TITLE, C_BG, C_GRID_1, C_GRID_2, C_TEXT, C_MUTED
from input_layer import Input
from particles import Particles
from sprites import Player
from sprites import Bullet  # for type usage at boss check etc
from missions import Mission1_Collect, Mission2_Hack, Mission3_Boss
from director import EnemyDirector

# Gameplay tunables
PLAYER_SPEED = 4.0
DASH_SPEED   = 9.0
DASH_MS      = 160
DASH_CD      = 800
BULLET_CD    = 160

class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(TITLE)
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font_big   = pygame.font.SysFont("consolas", 40)
        self.font       = pygame.font.SysFont("consolas", 22)
        self.font_small = pygame.font.SysFont("consolas", 16)

        self.bounds = pygame.Rect(0,0,WIDTH,HEIGHT)
        self.inputs = Input()
        self.particles = Particles()

        self.reset()
        self.state = "COUNTDOWN"  # COUNTDOWN -> DIALOG/PLAY

        self.countdown_ms = 3200  # 3..2..1..GO
        self.countdown_start = pygame.time.get_ticks()

    def reset(self):
        self.all_sprites    = pygame.sprite.Group()
        self.enemies        = pygame.sprite.Group()
        self.player_bullets = pygame.sprite.Group()
        self.enemy_bullets  = pygame.sprite.Group()
        self.pickups        = pygame.sprite.Group()  # shards
        self.objects        = pygame.sprite.Group()  # hack terminals etc.

        self.player = Player(center=(WIDTH//2, HEIGHT-100))
        self.all_sprites.add(self.player)

        self.missions = [Mission1_Collect(self), Mission2_Hack(self), Mission3_Boss(self)]
        self.mission_idx = 0
        self.current_mission = self.missions[self.mission_idx]
        self.dialog_queue = [(self.current_mission.name, self.current_mission.intro)]
        self.director = EnemyDirector(self)

        # start mission content
        self.current_mission.start()

        self.score = 0

    # ---------- Draw helpers ----------
    def draw_grid_bg(self, t):
        self.screen.fill(C_BG)
        cell = 40
        off = int((t*0.08) % cell)
        for x in range(-cell, WIDTH+cell, cell):
            pygame.draw.line(self.screen, C_GRID_1, (x+off,0), (x+off,HEIGHT))
        for y in range(0, HEIGHT, cell):
            pygame.draw.line(self.screen, C_GRID_1, (0,y), (WIDTH,y))
        # central pulse
        cx, cy = WIDTH//2, HEIGHT//2
        pulse = 0.5 + 0.5*math.sin(t*0.003)
        pygame.draw.circle(self.screen, (0,120+int(120*pulse),140), (cx,cy), 80, 1)

    def draw_hud(self):
        # hp bar
        bw,bh = 220,16
        x,y = 20,20
        pygame.draw.rect(self.screen, C_GRID_2, (x,y,bw,bh), border_radius=4)
        pct = max(0, min(1, self.player.hp/120))
        col = (60,220,120) if pct>0.4 else (230,70,70)
        pygame.draw.rect(self.screen, col, (x,y,int(bw*pct),bh), border_radius=4)
        self.screen.blit(self.font_small.render(f"HP {self.player.hp}/120", True, C_TEXT), (x,y+18))

        # mission text
        m = self.current_mission
        self.screen.blit(self.font_small.render(m.name, True, C_TEXT), (20, 46))
        self.screen.blit(self.font_small.render(m.objective, True, (150,180,190)), (20, 62))

        # controls
        hint = "WASD move • Space shoot • Shift dash • E hack • P pause"
        tt = self.font_small.render(hint, True, (150,180,190))
        self.screen.blit(tt, (WIDTH - tt.get_width() - 20, HEIGHT - 26))

    def draw_dialog_box(self, title, text):
        s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        s.fill((0,0,0,160)); self.screen.blit(s, (0,0))
        box = pygame.Rect(WIDTH//2-380, HEIGHT//2-120, 760, 240)
        pygame.draw.rect(self.screen, C_GRID_2, box, border_radius=10)
        pygame.draw.rect(self.screen, (0,255,180), box, 2, border_radius=10)
        t1 = self.font_big.render(title, True, C_TEXT)
        self.screen.blit(t1, (box.x+20, box.y+16))
        # wrap text
        words = text.split()
        lines, line = [], ""
        for w in words:
            test = (line + " " + w).strip()
            if self.font.size(test)[0] < box.width-40: line = test
            else: lines.append(line); line = w
        if line: lines.append(line)
        y = box.y + 70
        for ln in lines[:6]:
            t = self.font.render(ln, True, C_MUTED)
            self.screen.blit(t, (box.x+20, y)); y += 26
        hint = self.font_small.render("Press Enter to continue…", True, C_MUTED)
        self.screen.blit(hint, (box.centerx - hint.get_width()//2, box.bottom-28))

    def draw_world(self, overlay=False):
        t = pygame.time.get_ticks()
        self.draw_grid_bg(t)

        # draw groups (ORDER matters)
        self.pickups.draw(self.screen)         # shards first
        self.objects.draw(self.screen)         # hack terminals
        self.enemies.draw(self.screen)
        self.enemy_bullets.draw(self.screen)
        self.player_bullets.draw(self.screen)
        self.screen.blit(self.player.image, self.player.rect)

        self.current_mission.draw_extra(self.screen)
        self.particles.draw(self.screen)
        self.draw_hud()

        if overlay:
            s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            s.fill((0,0,0,130)); self.screen.blit(s,(0,0))

        foot = self.font_small.render("NEON/HACK • Story Mode • Keyboard (Gamepad-ready)", True, (120,150,160))
        self.screen.blit(foot, (10, HEIGHT-22))

    # ---------- Loop ----------
    def update(self, dt):
        events = pygame.event.get()
        for e in events:
            if e.type == pygame.QUIT:
                pygame.quit(); sys.exit(0)

        dx, dy, shoot, dash, interact, quit_, advance, pause_toggle, enter_edge = self.inputs.poll(events)
        if quit_:
            pygame.quit(); sys.exit(0)

        # Countdown before start
        if self.state == "COUNTDOWN":
            self.draw_world()
            elapsed = pygame.time.get_ticks() - self.countdown_start
            left = max(0, self.countdown_ms - elapsed)
            # 3..2..1..GO
            phase = int(left / 800)  # 0..3
            text = ["GO", "1", "2", "3"][phase] if phase < 4 else "3"
            timg = self.font_big.render(text, True, (0,255,180))
            self.screen.blit(timg, (WIDTH//2 - timg.get_width()//2, HEIGHT//2 - 120))
            pygame.display.flip()
            self.clock.tick(60)
            if left <= 0:
                self.state = "DIALOG" if self.dialog_queue else "PLAY"
            return

        # Dialog handling
        if self.state == "DIALOG":
            self.draw_world(overlay=True)
            title, text = self.dialog_queue[0]
            self.draw_dialog_box(title, text)
            pygame.display.flip()
            self.clock.tick(30)
            if enter_edge:
                self.dialog_queue.pop(0)
                if not self.dialog_queue:
                    self.state = "PLAY"
            return

        # Toggle pause on edge
        if pause_toggle:
            self.state = "PAUSE" if self.state != "PAUSE" else "PLAY"

        if self.state == "PAUSE":
            self.draw_world(overlay=True)
            timg = self.font_big.render("PAUSED", True, C_TEXT)
            self.screen.blit(timg, (WIDTH//2 - timg.get_width()//2, HEIGHT//2 - 20))
            pygame.display.flip()
            self.clock.tick(30)
            return

        # -------- PLAY --------
        now = pygame.time.get_ticks()
        # Movement
        mv = pygame.Vector2(dx, dy)
        if mv.length() > 1: mv.scale_to_length(1)
        speed = DASH_SPEED if self.player.is_dashing(now) else PLAYER_SPEED
        self.player.move(mv.x*speed, mv.y*speed, self.bounds)

        # Shooting
        if shoot and self.player.can_shoot(now, BULLET_CD):
            self.player.shoot(now, self.player_bullets, BULLET_CD, self.particles)
            self.all_sprites.add(self.player_bullets)

        # Dash
        if dash and self.player.can_dash(now, DASH_CD):
            self.player.start_dash(now, DASH_MS)
            # dash puff
            for _ in range(10):
                ang = random.uniform(0, 6.28318)
                self.particles.add(self.player.rect.centerx, self.player.rect.centery,
                                   life=240, vx=math.cos(ang)*1.2, vy=math.sin(ang)*1.2,
                                   size=2, color=(0,255,180))

        # Updates
        self.all_sprites.update()
        self.particles.update(dt)

        # Collisions
        if pygame.sprite.spritecollide(self.player, self.enemy_bullets, True):
            dmg = 7 if self.player.is_dashing(now) else 12
            self.player.hp -= dmg
        if pygame.sprite.spritecollide(self.player, self.enemies, False):
            self.player.hp -= 2 if self.player.is_dashing(now) else 4

        # Mission & waves
        self.current_mission.update(dt)
        self.director.update(dt)

        # Mission complete?
        if self.current_mission.is_complete():
            self.mission_idx += 1
            if self.mission_idx >= len(self.missions):
                self.state = "WIN"
            else:
                self.current_mission = self.missions[self.mission_idx]
                self.dialog_queue = [(self.current_mission.name, self.current_mission.intro)]
                # clear heat
                for g in (self.enemies, self.enemy_bullets):
                    for s in list(g): s.kill()
                self.current_mission.start()
                self.state = "DIALOG"

        # Death / Win
        if self.player.hp <= 0:
            self.state = "GAMEOVER"

        # Draw
        self.draw_world()
        # End overlays
        if self.state == "GAMEOVER":
            self.draw_end("TRACE LOST", "Press Enter to restart • Esc to quit")
        elif self.state == "WIN":
            self.draw_end("BREACH COMPLETE", "Press Enter to replay • Esc to quit")

        pygame.display.flip()
        self.clock.tick(60)

    def draw_end(self, title, subtitle):
        s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        s.fill((0,0,0,170)); self.screen.blit(s, (0,0))
        t1 = self.font_big.render(title, True, C_TEXT)
        t2 = self.font.render(subtitle, True, C_MUTED)
        self.screen.blit(t1, (WIDTH//2 - t1.get_width()//2, HEIGHT//2 - 40))
        self.screen.blit(t2, (WIDTH//2 - t2.get_width()//2, HEIGHT//2 + 10))
        keys = pygame.key.get_pressed()
        if keys[pygame.K_RETURN]:
            self.__init__()  # restart
        elif keys[pygame.K_ESCAPE]:
            pygame.quit(); sys.exit(0)

def main():
    g = Game()
    while True:
        dt = g.clock.get_time()
        g.update(dt)

if __name__ == "__main__":
    main()
