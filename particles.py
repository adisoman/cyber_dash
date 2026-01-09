# particles.py
import pygame, math

def clamp(v,a,b): return max(a, min(b, v))

class Particles:
    def __init__(self):
        self.ps = []

    def add(self, x, y, life=300, vx=0.0, vy=0.0, size=3, color=(0,255,180)):
        # x, y, life(ms), vx, vy, size, color
        self.ps.append([x, y, life, vx, vy, size, color])

    def update(self, dt):
        keep = []
        for p in self.ps:
            p[0] += p[3] * (dt/16.0)
            p[1] += p[4] * (dt/16.0)
            p[2] -= dt
            if p[2] > 0: keep.append(p)
        self.ps = keep

    def draw(self, surf):
        for x,y,life,vx,vy,size,color in self.ps:
            alpha = clamp(int(255 * (life/300)), 20, 255)
            s = pygame.Surface((size*2, size*2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*color[:3], alpha), (size, size), size)
            surf.blit(s, (x-size, y-size), special_flags=pygame.BLEND_PREMULTIPLIED)
