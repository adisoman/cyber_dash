# input_layer.py
import pygame

class Input:
    """
    Keyboard-first input with clean edge-triggered toggles.
    Ready for easy gamepad extension later.
    """
    def __init__(self):
        self.enable_gamepad = False
        pygame.joystick.init()
        self.pad = None
        if self.enable_gamepad and pygame.joystick.get_count() > 0:
            self.pad = pygame.joystick.Joystick(0); self.pad.init()

        self.pause_pressed = False
        self.enter_pressed = False

    def poll(self, events):
        """Read continuous state + edge toggles from this frame's events."""
        keys = pygame.key.get_pressed()
        dx = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a])
        dy = (keys[pygame.K_DOWN]  or keys[pygame.K_s]) - (keys[pygame.K_UP]   or keys[pygame.K_w])
        shoot = keys[pygame.K_SPACE]
        dash  = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
        interact = keys[pygame.K_e]
        quit_ = keys[pygame.K_ESCAPE]
        advance = keys[pygame.K_RETURN] or keys[pygame.K_SPACE]

        # Edge-triggered toggles (P, Enter)
        pause_toggle = False
        enter_edge = False
        for e in events:
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_p:
                    pause_toggle = True
                if e.key == pygame.K_RETURN:
                    enter_edge = True

        return float(dx), float(dy), shoot, dash, interact, quit_, advance, pause_toggle, enter_edge
