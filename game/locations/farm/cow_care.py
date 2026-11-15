"""Modal cattle care: brushing both cows earns the reward."""

import math
import random

import arcade

from game.app.constants import BACKGROUNDS_DIR, ITEMS_DIR, FONTS_DIR, SOUND_EFFECT_DIR
from game.shared.audio import LoopingSoundEffect, SoundEffect, sound_scaled
from game.shared.widgets.panel import draw_panel, draw_rounded


class CowCarePopup:
    BRUSH_DISTANCE = 1200
    CELEBRATION_SECONDS = 1.8
    FADE_SECONDS = .35
    STROKE_GRACE = .20
    BRUSH_VOLUME = 100
    COAT = (710, 450, 1210, 735)
    CLOSE = (1390, 830, 1495, 940)

    def __init__(self, cows, on_close):
        self.on_close = on_close
        self.closed = False
        self.current = 0
        self.brushed = [0.0 for _ in cows]
        self.celebration = None
        self.fade_in = 0.0
        self.stroke_time = 0.0
        self.dragging = False
        self.last = None
        self.pointer = (0, 0)
        self.particles = []
        self.brush_sound = LoopingSoundEffect(str(SOUND_EFFECT_DIR / 'brushing_4x.wav'), sound_scaled(self.BRUSH_VOLUME))
        self.moo = SoundEffect(str(SOUND_EFFECT_DIR / 'cow_moo.mp3'), sound_scaled(65))
        self.frame = arcade.SpriteList()
        path = BACKGROUNDS_DIR / 'barn_cow_care.png'
        if path.is_file():
            frame = arcade.Sprite(arcade.load_texture(path))
            frame.scale = min(1200 / frame.texture.width, 900 / frame.texture.height)
            frame.position = (960, 540)
            self.frame.append(frame)
        self.cows = arcade.SpriteList()
        for cow in cows:
            sprite = arcade.Sprite(cow.actions.clip('idle', 'right').texture)
            sprite.scale = 430 / sprite.texture.height
            sprite.position = (960, 590)
            self.cows.append(sprite)
        self.brush = arcade.SpriteList()
        path = ITEMS_DIR / 'animal' / 'brush.png'
        if path.is_file():
            sprite = arcade.Sprite(arcade.load_texture(path))
            sprite.scale = 90 / max(sprite.texture.width, sprite.texture.height)
            self.brush.append(sprite)
        arcade.load_font(str(FONTS_DIR / 'PixelifySans-Bold.ttf'))
        self.status = arcade.Text('', 960, 400, (100, 58, 31), 23,
                                  font_name='Pixelify Sans', anchor_x='center', anchor_y='center')
        self.hint = arcade.Text('', 960, 360, (120, 80, 49), 18,
                                font_name='Pixelify Sans', anchor_x='center', anchor_y='center')
    @staticmethod
    def inside(rect, x, y):
        return rect[0] <= x <= rect[2] and rect[1] <= y <= rect[3]

    def stop_brushing(self):
        self.stroke_time = 0
        self.brush_sound.stop()

    def close(self, completed=False):
        if self.closed:
            return
        self.closed = True
        self.stop_brushing()
        self.on_close(completed and bool(self.brushed)
                      and all(v >= self.BRUSH_DISTANCE for v in self.brushed))

    def on_key_press(self, key):
        if key == arcade.key.ESCAPE:
            self.close()

    def on_mouse_motion(self, x, y):
        self.pointer = (x, y)

    def on_mouse_press(self, x, y, button):
        self.pointer = (x, y)
        if button != arcade.MOUSE_BUTTON_LEFT:
            return
        if self.inside(self.CLOSE, x, y):
            self.close()
            return
        if self.celebration is not None or self.fade_in > 0:
            return
        self.dragging = self.inside(self.COAT, x, y)
        self.last = (x, y) if self.dragging else None

    def on_mouse_drag(self, x, y):
        self.pointer = (x, y)
        if not self.dragging or self.celebration is not None or self.fade_in > 0:
            return
        if not self.inside(self.COAT, x, y):
            self.last = None
            self.stop_brushing()
            return
        if self.last:
            dx, dy = x - self.last[0], y - self.last[1]
            distance = min(65, math.hypot(dx, dy))
            if distance > 1:
                self.brushed[self.current] = min(self.BRUSH_DISTANCE, self.brushed[self.current] + distance)
                self.stroke_time = self.STROKE_GRACE
                self.brush_sound.volume = sound_scaled(self.BRUSH_VOLUME)
                self.brush_sound.set_active(True)
                for _ in range(3):
                    self.particles.append([x + random.uniform(-30, 30), y + random.uniform(-15, 20),
                                           random.uniform(-35, 35), random.uniform(25, 70), .5,
                                           random.choice((True, False))])
                self.particles = self.particles[-90:]
                if self.brushed[self.current] >= self.BRUSH_DISTANCE:
                    self.celebration = 0.0
                    self.dragging = False
                    self.stop_brushing()
                    self.moo.volume = sound_scaled(65)
                    self.moo.play()
        self.last = (x, y)

    def on_mouse_release(self, x, y, button):
        if button != arcade.MOUSE_BUTTON_LEFT:
            return
        self.dragging = False
        self.last = None
        self.stop_brushing()

    def update(self, dt):
        if self.closed:
            return
        self.stroke_time = max(0, self.stroke_time - dt)
        if self.stroke_time == 0:
            self.brush_sound.stop()
        self.fade_in = max(0, self.fade_in - dt)
        for p in self.particles:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[4] -= dt
        self.particles = [p for p in self.particles if p[4] > 0]
        if self.celebration is not None:
            self.celebration += dt
            if self.celebration >= self.CELEBRATION_SECONDS:
                self.celebration = None
                self.last = None
                if self.current + 1 < len(self.cows):
                    self.current += 1
                    self.fade_in = self.FADE_SECONDS
                else:
                    self.close(True)

    def draw(self):
        arcade.draw_lrbt_rectangle_filled(0, 1920, 0, 1080, (15, 12, 9, 190))
        if self.frame:
            self.frame.draw(pixelated=True)
        else:
            draw_panel(360, 90, 1560, 990)
        cow = self.cows[self.current]
        cow.position = (960, 590)
        alpha = 1 - self.fade_in / self.FADE_SECONDS
        if self.celebration is not None:
            alpha = min(1, (self.CELEBRATION_SECONDS - self.celebration) / self.FADE_SECONDS)
        cow.alpha = round(255 * max(0, alpha))
        arcade.draw_sprite(cow, pixelated=True)
        cow.alpha = 255
        value = self.brushed[self.current] / self.BRUSH_DISTANCE
        if value:
            left, bottom, width, height = 360, 90, 1200, 900
            if self.frame:
                frame = self.frame[0]
                width, height = frame.width, frame.height
                left, bottom = frame.center_x - width / 2, frame.center_y - height / 2
            x, y = left + width * .274, bottom + height * .178
            end, top = x + width * .490 * value, bottom + height * .210
            draw_rounded(x, y, end, top, 7, (109, 150, 62))
            if end - x > 8:
                draw_rounded(x + 3, top - 7, end - 3, top - 3, 2, (174, 202, 110))
        self.status.text = f'Cow {self.current + 1} / {len(self.cows)}    ·    {round(value * 100)}% brushed'
        self.hint.text = 'Happy and pampered!' if self.celebration is not None else 'Click, hold and sweep across the coat'
        self.status.draw()
        self.hint.draw()
        for x, y, _, _, life, sparkle in self.particles:
            color = (255, 223, 148, round(200 * life / .5))
            if sparkle:
                arcade.draw_line(x - 5, y, x + 5, y, color, 3)
                arcade.draw_line(x, y - 5, x, y + 5, color, 3)
            else:
                arcade.draw_circle_filled(x, y, 4 + (1 - life / .5) * 5, color)
        if self.celebration is not None:
            self.draw_hearts()
        elif self.inside(self.COAT, *self.pointer) and self.brush:
            self.brush[0].position = self.pointer
            self.brush.draw(pixelated=True)

    def draw_hearts(self, offset_x=0):
        pattern = ('0110110', '1111111', '1111111', '0111110', '0011100', '0001000')
        for i, (x, y) in enumerate(((705, 615), (770, 735), (975, 790), (1170, 735), (1240, 610))):
            age = self.celebration - i * .09
            if age < 0:
                continue
            alpha = round(255 * min(1, age / .15) * max(0, 1 - age / 1.8))
            for row, cells in enumerate(pattern):
                for col, cell in enumerate(cells):
                    if cell == '1':
                        px = x + offset_x + (col - 3) * 5 + math.sin(age * 4 + i) * 10
                        py = y + age * 65 - row * 5
                        arcade.draw_lrbt_rectangle_filled(px, px + 5, py, py + 5, (228, 89, 121, alpha))
