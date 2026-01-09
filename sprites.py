# sprites.py
import pygame, math, random

# Theme colors (duplicated locally for simplicity)
C_NEON     = (0,255,180)
C_NEON_2   = (0,220,255)
C_DANGER   = (255,70,110)
C_WARN     = (255,200,40)

def vnorm(x, y):
    n = math.hypot(x, y)
    return (x/n, y/n) if n else (0.0, 0.0)

# ---- Tunables shared by modules ----
PLAYER_RADIUS = 14
BULLET_SPEED  = 11
ENEMY_R       = 10

class Bullet(pygame.sprite.Sprite):
    def __init__(self, x, y, dx, dy, speed=BULLET_SPEED, color=C_NEON_2, r=3):
        super().__init__()
        vx, vy = vnorm(dx, dy)
        self.vx = vx * speed
        self.vy = vy * speed
        self.image = pygame.Surface((r*2, r*2), pygame.SRCALPHA)
        pygame.draw.circle(self.image, color, (r, r), r)
        self.rect = self.image.get_rect(center=(x, y))

    def update(self):
        self.rect.x += self.vx; self.rect.y += self.vy
        if (self.rect.right < -12 or self.rect.left > 1040 or
            self.rect.bottom < -12 or self.rect.top > 680):
            self.kill()

class Player(pygame.sprite.Sprite):
    def __init__(self, center, max_hp=120):
        super().__init__()
        self.r = PLAYER_RADIUS
        self.image = pygame.Surface((self.r*2, self.r*2), pygame.SRCALPHA)
        pygame.draw.circle(self.image, C_NEON, (self.r, self.r), self.r)
        pygame.draw.circle(self.image, C_NEON_2, (self.r, self.r), self.r, 2)
        self.rect = self.image.get_rect(center=center)
        self.hp = max_hp
        self.dir = pygame.Vector2(1,0)
        self.last_shot = 0
        self.last_dash = -800
        self.dash_until = 0

    def move(self, vx, vy, bounds):
        self.rect.x += vx; self.rect.y += vy
        self.rect.clamp_ip(bounds)
        if vx or vy: self.dir.update(vx, vy)

    def can_shoot(self, now, cd_ms):  return (now - self.last_shot) >= cd_ms
    def can_dash(self, now, cd_ms):   return (now - self.last_dash) >= cd_ms
    def is_dashing(self, now):        return now < self.dash_until
    def start_dash(self, now, dash_ms):
        self.last_dash = now; self.dash_until = now + dash_ms

    def shoot(self, now, bullets_group, cd_ms=BULLET_SPEED, particles=None):
        d = self.dir if self.dir.length() else pygame.Vector2(1,0)
        b = Bullet(self.rect.centerx, self.rect.centery, d.x, d.y)
        bullets_group.add(b)
        self.last_shot = now
        if particles:
            for _ in range(3):
                particles.add(self.rect.centerx + d.x*16, self.rect.centery + d.y*16,
                              life=220, vx=d.x*0.5*random.uniform(0.5,1.5),
                              vy=d.y*0.5*random.uniform(0.5,1.5),
                              size=2, color=C_NEON_2)

class EnemyChaser(pygame.sprite.Sprite):
    def __init__(self, player, speed=1.2):
        super().__init__()
        self.player = player
        # CHANGE: run chasers at 85% of original speed
        self.speed = speed * 0.50
        self.image = pygame.Surface((ENEMY_R*2, ENEMY_R*2), pygame.SRCALPHA)
        pygame.draw.circle(self.image, C_DANGER, (ENEMY_R, ENEMY_R), ENEMY_R)
        pygame.draw.circle(self.image, (255,255,255), (ENEMY_R, ENEMY_R), ENEMY_R, 2)
        self.rect = self.image.get_rect(center=self._spawn_edge())

    def _spawn_edge(self):
        side = random.choice(["t","b","l","r"])
        w, h = 1024, 640
        if side=="t": return (random.randint(0,w), -20)
        if side=="b": return (random.randint(0,w), h+20)
        if side=="l": return (-20, random.randint(0,h))
        return (w+20, random.randint(0,h))

    def update(self):
        px, py = self.player.rect.center
        ex, ey = self.rect.center
        dx, dy = vnorm(px-ex, py-ey)
        jitter = 0.2
        self.rect.x += (dx + random.uniform(-jitter, jitter)) * self.speed*2.2
        self.rect.y += (dy + random.uniform(-jitter, jitter)) * self.speed*2.2

class EnemyShooter(pygame.sprite.Sprite):
    def __init__(self, player, enemy_bullets_group, speed=1.2, cd=(900,1400)):
        super().__init__()
        self.player = player
        self.enemy_bullets = enemy_bullets_group
        self.speed = speed
        # CHANGE: 3x longer cooldown window => ~1/3 as many shots
        self.cd = (int(cd[0] * 3), int(cd[1] * 5))
        self.image = pygame.Surface((ENEMY_R*2, ENEMY_R*2), pygame.SRCALPHA)
        pygame.draw.rect(self.image, C_WARN, (2,2,ENEMY_R*2-4,ENEMY_R*2-4), border_radius=6)
        pygame.draw.rect(self.image, (255,255,255), (1,1,ENEMY_R*2-2,ENEMY_R*2-2), 2, border_radius=6)
        self.rect = self.image.get_rect(center=(random.randint(60, 964), random.randint(60, 580)))
        self.next_shot = pygame.time.get_ticks() + random.randint(*self.cd)

    def update(self):
        px, py = self.player.rect.center
        ex, ey = self.rect.center
        dx, dy = px-ex, py-ey
        d = math.hypot(dx, dy)
        if d < 160: vx, vy = vnorm(-dx, -dy)
        else:       vx, vy = vnorm(dx, dy)
        self.rect.x += vx * self.speed*1.5
        self.rect.y += vy * self.speed*1.5
        now = pygame.time.get_ticks()
        if now >= self.next_shot:
            vx, vy = vnorm(px-ex, py-ey)
            self.enemy_bullets.add(Bullet(ex, ey, vx, vy, speed=6, color=C_DANGER, r=3))
            self.next_shot = now + random.randint(*self.cd)

class DataShard(pygame.sprite.Sprite):
    def __init__(self, pos):
        super().__init__()
        r = 9
        self.image = pygame.Surface((r*2, r*2), pygame.SRCALPHA)
        pygame.draw.polygon(self.image, C_NEON_2, [(r,2),(2,r),(r,2*r-2),(2*r-2,r)], 2)
        self.rect = self.image.get_rect(center=pos)

class HackTerminal(pygame.sprite.Sprite):
    def __init__(self, pos):
        super().__init__()
        self.image = pygame.Surface((40,40), pygame.SRCALPHA)
        pygame.draw.rect(self.image, (0,180,120), (0,0,40,40), border_radius=6)
        pygame.draw.rect(self.image, (230,255,255), (0,0,40,40), 2, border_radius=6)
        self.rect = self.image.get_rect(center=pos)
        self.progress = 0
        self.hacked = False
