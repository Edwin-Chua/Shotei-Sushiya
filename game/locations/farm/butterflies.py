"""Small ambient butterflies hovering over the farm's flower beds."""

import math

import arcade


class FarmButterflies:
    # Canvas-space flower patches, away from roofs and the open sea.
    PATCHES = ((390, 520), (650, 540), (990, 430), (1110, 765),
               (1510, 610), (830, 320))
    COLOURS = ((255, 193, 78), (127, 207, 250), (207, 159, 245))
    WING_SPEED = 13.0

    def __init__(self):
        self.elapsed = 0.0

    def update(self, dt):
        self.elapsed += dt

    def pose(self, index):
        cx, cy = self.PATCHES[index]
        phase = index * 1.73
        t = self.elapsed
        x = cx + math.sin(t * .65 + phase) * 38 + math.sin(t * 1.3 + phase) * 9
        y = cy + math.cos(t * .47 + phase) * 22 + math.sin(t * 2.8 + phase) * 4
        wing = 2 + abs(math.sin(t * self.WING_SPEED + phase)) * 9
        return x, y, wing

    def draw(self):
        for index in range(len(self.PATCHES)):
            x, y, wing = self.pose(index)
            colour = self.COLOURS[index % len(self.COLOURS)]
            arcade.draw_ellipse_filled(x, y - 14, 10, 3, (55, 65, 45, 45))
            for side in (-1, 1):
                points = ((x, y), (x + side * wing * .65, y + 10),
                          (x + side * wing, y + 7), (x + side * wing, y + 2),
                          (x + side * wing * .6, y), (x + side * wing * .8, y - 5),
                          (x + side * wing * .35, y - 8), (x, y - 3))
                arcade.draw_polygon_filled(points, (65, 52, 55))
                inset = [(x + (px - x) * .8, y + (py - y) * .8) for px, py in points]
                arcade.draw_polygon_filled(inset, colour)
                arcade.draw_circle_filled(x + side * wing * .6, y + 5, 1.5,
                                          (255, 247, 214))
            arcade.draw_line(x, y - 5, x, y + 4, (61, 47, 43), 2)
            arcade.draw_line(x, y + 3, x - 3, y + 8, (61, 47, 43), 1)
            arcade.draw_line(x, y + 3, x + 3, y + 8, (61, 47, 43), 1)
