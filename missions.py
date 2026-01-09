# missions.py
import pygame, math, random
from sprites import DataShard, HackTerminal, EnemyChaser, EnemyShooter
from particles import clamp
from theme import WIDTH, HEIGHT

HACK_RADIUS   = 56
HACK_TIME_MS  = 2800

C_TEXT  = (220,235,240)
C_NEON  = (0,255,180)
C_NEON2 = (0,220,255)

class MissionBase:
    name = "Mission"
    intro = ""
    objective = ""
    def __init__(self, game): self.game = game
    def start(self): pass
    def update(self, dt): pass
    def draw_extra(self, surf): pass
    def is_complete(self): return False
    def allow_waves(self): return True  # whether the wave director may spawn waves

class Mission1_Collect(MissionBase):
    name = "1. Breach Cache"
    intro = "Collect the DATA SHARDS to bootstrap the breach key."
    objective = "Collect 6 Data Shards."

    def start(self):
        self.target = 6
        self.collected = 0
        # spawn shards
        for _ in range(self.target + 2):
            self.game.pickups.add(
                DataShard((random.randint(60, WIDTH-60),
                           random.randint(80, HEIGHT-80)))
            )
        # light patrols
        for _ in range(4):
            e = EnemyChaser(self.game.player, speed=1.4)
            self.game.enemies.add(e); self.game.all_sprites.add(e)

    def update(self, dt):
        got = pygame.sprite.spritecollide(self.game.player, self.game.pickups, True)
        if got:
            self.collected += len(got)
            for g in got:
                self.game.particles.add(g.rect.centerx, g.rect.centery, life=260, size=3, color=C_NEON2)
        # bring a shooter mid-way
        if self.collected >= self.target//2 and not getattr(self, "_spawned_shooter", False):
            self._spawned_shooter = True
            s = EnemyShooter(self.game.player, self.game.enemy_bullets)
            self.game.enemies.add(s); self.game.all_sprites.add(s)

    def is_complete(self):
        return self.collected >= self.target

    def draw_extra(self, surf):
        f = self.game.font
        surf.blit(f.render(f"Shards: {self.collected}/{self.target}", True, C_TEXT), (20, 80))

class Mission2_Hack(MissionBase):
    name = "2. Disable ICE Nodes"
    intro = "Hack three SECURITY TERMINALS. Stay within ring and hold E to accelerate."
    objective = "Hack 3 terminals."

    def start(self):
        self.needed = 3
        self.hacked = 0
        positions = [(200,150), (WIDTH-220,180), (WIDTH//2, HEIGHT-160)]
        for p in positions:
            self.game.objects.add(HackTerminal(p))
        # higher threat
        for _ in range(3):
            e = EnemyChaser(self.game.player, speed=1.6)
            self.game.enemies.add(e); self.game.all_sprites.add(e)
        for _ in range(2):
            e = EnemyShooter(self.game.player, self.game.enemy_bullets, speed=1.2)
            self.game.enemies.add(e); self.game.all_sprites.add(e)

    def update(self, dt):
        keys = pygame.key.get_pressed()
        interact = keys[pygame.K_e]
        for node in list(self.game.objects):
            if not isinstance(node, HackTerminal) or node.hacked:
                continue
            px, py = self.game.player.rect.center
            dist = math.hypot(px-node.rect.centerx, py-node.rect.centery)
            if dist <= HACK_RADIUS:
                node.progress += dt * (2.5 if interact else 1.0)
                if node.progress >= HACK_TIME_MS:
                    node.hacked = True
                    self.hacked += 1
                    self.game.particles.add(node.rect.centerx, node.rect.centery, life=400, size=4, color=C_NEON)

    def draw_extra(self, surf):
        # rings & progress
        for node in self.game.objects:
            if isinstance(node, HackTerminal):
                col = (60,220,140) if node.hacked else (40,140,120)
                pygame.draw.circle(surf, col, node.rect.center, HACK_RADIUS, 2)
                if not node.hacked:
                    pct = clamp(node.progress / HACK_TIME_MS, 0, 1.0)
                    pygame.draw.arc(
                        surf, C_NEON2,
                        (node.rect.centerx-26, node.rect.centery-26, 52, 52),
                        -1.5708, -1.5708 + (6.28318*pct), 3
                    )
        surf.blit(self.game.font.render(f"Hacked: {self.hacked}/{self.needed}", True, C_TEXT), (20, 80))

    def is_complete(self): return self.hacked >= self.needed

class Mission3_Boss(MissionBase):
    name = "3. Breach the CORE"
    intro = "Defeat the FIREWALL CORE. Dodge volleys. Hit when its shield drops."
    objective = "Destroy the Core."
    def allow_waves(self): return False

    def start(self):
        self.core = pygame.Rect(WIDTH//2-28, HEIGHT//2-28, 56, 56)
        self.core_hp = 120
        self.shield_up = True
        self.phase_timer = 0
        self.volley_cd = 0
        self.orbiters = [[i*(6.28318/6), 80] for i in range(6)]
        # add crowd
        for _ in range(6):
            e = EnemyChaser(self.game.player, speed=1.8)
            self.game.enemies.add(e); self.game.all_sprites.add(e)

    def update(self, dt):
        self.phase_timer += dt
        self.volley_cd -= dt
        if self.phase_timer >= 3500:
            self.shield_up = not self.shield_up
            self.phase_timer = 0
        if self.volley_cd <= 0:
            cx, cy = self.core.center
            for k in range(10):
                ang = k*(6.28318/10)
                vx, vy = math.cos(ang), math.sin(ang)
                from sprites import Bullet
                self.game.enemy_bullets.add(Bullet(cx, cy, vx, vy, 7, color=(255,70,110), r=3))
            self.volley_cd = 1200
        # orbit spin
        for orb in self.orbiters:
            orb[0] += 0.002*dt
        # hits
        for b in list(self.game.player_bullets):
            if self.core.collidepoint(b.rect.center):
                if not self.shield_up:
                    self.core_hp -= 4
                    self.game.particles.add(b.rect.centerx, b.rect.centery, life=260, size=3, color=C_NEON2)
                b.kill()

    def draw_extra(self, surf):
        cx, cy = self.core.center
        if self.shield_up:
            pygame.draw.circle(surf, (0,190,255), (cx, cy), 46, 2)
        pygame.draw.rect(surf, (255, 90, 140), self.core, border_radius=8)
        pygame.draw.rect(surf, (255,255,255), self.core, 2, border_radius=8)
        for ang, rad in self.orbiters:
            ox, oy = cx + math.cos(ang)*rad, cy + math.sin(ang)*rad
            pygame.draw.circle(surf, (255,140,200), (int(ox), int(oy)), 6)
        # boss HP
        bw = 260; bh = 14
        x = WIDTH//2 - bw//2; y = 70
        pygame.draw.rect(surf, (10,18,26), (x,y,bw,bh), border_radius=4)
        hp_pct = max(0, min(1, self.core_hp/120))
        col = (60,220,120) if hp_pct>0.5 else (230,70,70)
        pygame.draw.rect(surf, col, (x,y,int(bw*hp_pct),bh), border_radius=4)

    def is_complete(self): return self.core_hp <= 0
