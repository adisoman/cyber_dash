# director.py
import random
from sprites import EnemyChaser, EnemyShooter

class EnemyDirector:
    """
    Spawns fresh waves when arena is clear.
    Disabled during boss mission (Mission3_Boss.allow_waves() == False).
    """
    def __init__(self, game):
        self.game = game
        self.wave = 0
        self.cooldown = 0

    def update(self, dt):
        if not self.game.current_mission.allow_waves():
            return
        # If no enemies, start cooldown then spawn a wave
        if len(self.game.enemies) == 0:
            self.cooldown += dt
            if self.cooldown >= 900:  # ~0.9s after clear
                self.spawn_wave()
                self.cooldown = 0
        else:
            self.cooldown = 0

    def spawn_wave(self):
        self.wave += 1
        n = 4 + self.wave  # slight ramp
        # Mix a shooter every 2 waves
        for _ in range(n):
            e = EnemyChaser(self.game.player, speed=1.4 + 0.1*self.wave)
            self.game.enemies.add(e); self.game.all_sprites.add(e)
        if self.wave % 2 == 0:
            s = EnemyShooter(self.game.player, self.game.enemy_bullets, speed=1.1+0.05*self.wave)
            self.game.enemies.add(s); self.game.all_sprites.add(s)
