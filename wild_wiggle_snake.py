# ============================================================
#  Wild Wiggle Snake Game  —  pygame edition
#  Adapted from: Raspberry Pi "Wild Wiggle the Snake" project
#
#  HOW TO RUN:
#    1. pip install pygame
#    2. python wild_wiggle_snake.py
#
#  CONTROLS:
#    Arrow Keys  →  move the snake
#    P           →  pause / unpause
#    R           →  restart at any time
#
#  FLOWCHART:
#    START → [Start Screen] → Initialize Game → Get Keyboard Input
#    → Move Snake → Did Snake Eat Food?
#        YES → Grow Longer + Add Point + Spawn New Food
#        NO  → Collision? (Wall or Self)
#                YES → GAME OVER screen
#                NO  → keep looping
# ============================================================

import pygame
import math
import random
import sys


# ─────────────────────────────────────────────────────────────
#  STEP 1 — CONSTANTS
#  These are fixed settings that never change while the game runs.
# ─────────────────────────────────────────────────────────────

WINDOW_W = 700          # how wide the window is (in pixels)
WINDOW_H = 580          # how tall the window is (in pixels)
CELL     = 28           # size of one grid square (in pixels)
COLS     = WINDOW_W // CELL          # number of columns  = 25
ROWS     = (WINDOW_H - 60) // CELL   # number of rows (minus HUD bar)
FPS      = 60           # frames per second — how fast pygame redraws

# ── Snake speed ──────────────────────────────────────────────
# SPEED = how many frames pass before the snake moves one step.
# Higher number = MORE frames to wait = SLOWER snake.
# Try: 10 (fast)  /  20 (medium)  /  30 (slow — good for beginners!)
SPEED = 25

# ── Colours (Red, Green, Blue)  0–255 each ──────────────────
BG_COLOUR    = ( 15,  25,  35)   # dark navy background
GRID_COLOUR  = ( 25,  40,  55)   # faint grid lines
HEAD_COLOUR  = (217, 119,  87)   # warm orange — snake head
BODY_COLOUR  = (120, 140,  93)   # sage green  — snake body
FOOD_COLOUR  = (106, 155, 204)   # sky blue    — food dot
TEXT_COLOUR  = (250, 249, 245)   # off-white text
SCORE_COLOUR = (217, 119,  87)   # same orange for score number
OVER_COLOUR  = (220,  80,  60)   # red for "GAME OVER"

BTN_COLOUR      = (217, 119,  87)   # button — normal
BTN_HOVER       = (240, 145, 105)   # button — mouse on top
BTN_SHADOW      = (140,  70,  45)   # button — dark border
BTN_TEXT_COLOUR = (255, 255, 255)   # button label

# ── HUD (Heads-Up Display) bar at the top of the screen ─────
HUD_H    = 60    # height of the top info bar in pixels
GRID_TOP = HUD_H # the game grid starts just below the HUD


# ─────────────────────────────────────────────────────────────
#  STEP 2 — MATH HELPERS
#  These small functions handle the "Wild Wiggle" wave effect
#  and the pulsing food circle using sin / cos.
# ─────────────────────────────────────────────────────────────

def wiggle_offset(segment_index, tick, amplitude=3.5):
    """
    Makes each body segment shift slightly left/right/up/down
    using a sine wave — this creates the wiggling effect.

    segment_index : which body piece (0 = head, 1 = next, …)
    tick          : a counter that increases every frame
    amplitude     : how far the wiggle moves (pixels)

    Returns (dx, dy) — tiny pixel nudges for x and y.
    """
    phase = segment_index * 0.35 - tick * 0.10
    dx = math.sin(phase) * amplitude
    dy = math.cos(phase) * amplitude * 0.5
    return dx, dy


def pulse_radius(base, tick, amp=3.0, speed=0.06):
    """
    Returns a radius that grows and shrinks smoothly over time.
    Used to make the food dot "breathe".

    base  : the normal (middle) radius size
    tick  : frame counter
    amp   : how much bigger/smaller it gets
    speed : how fast it pulses
    """
    return base + math.sin(tick * speed) * amp


def lerp_colour(c1, c2, t):
    """
    Blends two colours together.
    t = 0.0 → returns c1 exactly
    t = 1.0 → returns c2 exactly
    t = 0.5 → returns a mix halfway between them

    Used to fade the snake body from bright green to almost-black.
    """
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


# ─────────────────────────────────────────────────────────────
#  STEP 3 — BUTTON CLASS
#  A reusable on-screen button that can be clicked with the mouse.
# ─────────────────────────────────────────────────────────────

class Button:
    """
    A clickable button drawn on screen.

    How to use:
        my_btn = Button(x, y, width, height, "Label", font)
        my_btn.draw(screen)          # call every frame
        my_btn.is_clicked(event)     # returns True when clicked
    """

    def __init__(self, x, y, w, h, label, font):
        self.rect  = pygame.Rect(x, y, w, h)   # position & size
        self.label = label                       # text shown on button
        self.font  = font

    def draw(self, screen):
        # Check if the mouse is hovering over the button
        hovered = self.rect.collidepoint(pygame.mouse.get_pos())

        # Draw a shadow slightly offset (gives a 3-D feel)
        shadow_rect = self.rect.move(4, 4)
        pygame.draw.rect(screen, BTN_SHADOW, shadow_rect, border_radius=14)

        # Draw the main button — lighter colour when hovered
        colour = BTN_HOVER if hovered else BTN_COLOUR
        pygame.draw.rect(screen, colour, self.rect, border_radius=14)

        # Draw a dark border
        pygame.draw.rect(screen, BTN_SHADOW, self.rect, width=2, border_radius=14)

        # Draw the label text, centred on the button
        text_surf = self.font.render(self.label, True, BTN_TEXT_COLOUR)
        text_x = self.rect.centerx - text_surf.get_width()  // 2
        text_y = self.rect.centery - text_surf.get_height() // 2
        screen.blit(text_surf, (text_x, text_y))

    def is_clicked(self, event):
        """Returns True only when the left mouse button is pressed on this button."""
        return (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.rect.collidepoint(event.pos)
        )


# ─────────────────────────────────────────────────────────────
#  STEP 4 — MAIN GAME CLASS
#  All game logic lives here, following the flowchart order.
# ─────────────────────────────────────────────────────────────

class SnakeGame:

    # ── 4a. Create the window and fonts ──────────────────────
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
        pygame.display.set_caption("Wild Wiggle Snake")
        self.clock  = pygame.time.Clock()

        # Font sizes: xl = biggest, xs = smallest
        self.font_xl = pygame.font.SysFont("Arial", 64, bold=True)
        self.font_lg = pygame.font.SysFont("Arial", 48, bold=True)
        self.font_md = pygame.font.SysFont("Arial", 28, bold=True)
        self.font_sm = pygame.font.SysFont("Arial", 18)
        self.font_xs = pygame.font.SysFont("Arial", 14)

        # Create the two buttons once (reused on different screens)
        btn_w, btn_h = 220, 58
        cx = WINDOW_W // 2 - btn_w // 2   # horizontal centre

        self.start_btn   = Button(cx, 340, btn_w, btn_h, "▶  START GAME", self.font_md)
        self.restart_btn = Button(cx, 380, btn_w, btn_h, "▶  PLAY AGAIN", self.font_md)

        self.hi_score = 0   # best score across all rounds this session
        self.tick     = 0   # frame counter — drives all animations

        # Go straight to the start screen
        self.show_start_screen()

    # ── 4b. START SCREEN ─────────────────────────────────────
    def show_start_screen(self):
        """
        Shows the title screen with an animated demo snake.
        Waits until the player clicks START or presses Enter / Space.
        """
        # A short snake sitting in the middle — just for looks
        demo_snake = [(COLS // 2 + i, ROWS // 2) for i in range(-6, 3)]
        demo_food  = (COLS // 2 + 6, ROWS // 2 - 3)

        while True:
            self.tick += 1

            # Handle events (quit, key press, or button click)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self.initialize_game()
                        self.run()
                        return
                if self.start_btn.is_clicked(event):
                    self.initialize_game()
                    self.run()
                    return

            # Draw the start screen
            self.screen.fill(BG_COLOUR)
            self._draw_grid()
            self._draw_snake_segments(demo_snake, direction=(1, 0))
            self._draw_food_dot(demo_food)

            # Title text
            title = self.font_xl.render("SNAKE", True, HEAD_COLOUR)
            self.screen.blit(title, (WINDOW_W // 2 - title.get_width() // 2, 130))

            subtitle = self.font_sm.render("Wild Wiggle Edition", True, TEXT_COLOUR)
            self.screen.blit(subtitle, (WINDOW_W // 2 - subtitle.get_width() // 2, 210))

            # Controls hint
            for i, line in enumerate([
                "Use  ←  ↑  →  ↓  Arrow Keys  to move",
                "P = Pause     R = Restart",
            ]):
                surf = self.font_xs.render(line, True, GRID_COLOUR)
                self.screen.blit(surf, (WINDOW_W // 2 - surf.get_width() // 2, 270 + i * 22))

            # START button
            self.start_btn.draw(self.screen)

            hint = self.font_xs.render("or press  Enter  /  Space", True, GRID_COLOUR)
            self.screen.blit(hint, (WINDOW_W // 2 - hint.get_width() // 2, 412))

            pygame.display.flip()
            self.clock.tick(FPS)

    # ─────────────────────────────────────────────────────────
    #  FLOWCHART STEP: Initialize Game
    #  Resets everything — snake, score, direction, food.
    # ─────────────────────────────────────────────────────────
    def initialize_game(self):
        mid_x = COLS // 2
        mid_y = ROWS // 2

        # Snake starts as 3 segments in the middle, facing right
        # Each segment is a (column, row) tuple
        self.snake = [
            (mid_x,     mid_y),   # head
            (mid_x - 1, mid_y),   # middle
            (mid_x - 2, mid_y),   # tail
        ]

        self.direction      = (1, 0)   # currently moving right  (col+1, row+0)
        self.next_direction = (1, 0)   # buffered input (applied on next move)

        self.score     = 0      # points this round
        self.game_over = False
        self.paused    = False
        self.move_tick = 0      # counts frames; snake moves when this hits SPEED

        self.spawn_food()       # place the first food dot

    # ─────────────────────────────────────────────────────────
    #  FLOWCHART STEP: Spawn New Food
    #  Pick a random empty cell and put food there.
    # ─────────────────────────────────────────────────────────
    def spawn_food(self):
        occupied = set(self.snake)   # cells the snake already fills
        while True:
            pos = (random.randint(0, COLS - 1),
                   random.randint(0, ROWS - 1))
            if pos not in occupied:  # found an empty cell
                self.food = pos
                break

    # ─────────────────────────────────────────────────────────
    #  FLOWCHART STEP: Get Keyboard Input
    #  Arrow keys change next_direction.
    #  The snake can't reverse — no going right when moving left, etc.
    # ─────────────────────────────────────────────────────────
    def get_keyboard_input(self, event):
        dx, dy = self.direction   # current movement direction

        # Only allow a turn if it's not a 180° reversal
        if   event.key == pygame.K_UP    and dy == 0:
            self.next_direction = ( 0, -1)
        elif event.key == pygame.K_DOWN  and dy == 0:
            self.next_direction = ( 0,  1)
        elif event.key == pygame.K_LEFT  and dx == 0:
            self.next_direction = (-1,  0)
        elif event.key == pygame.K_RIGHT and dx == 0:
            self.next_direction = ( 1,  0)

        # These work at any time
        elif event.key == pygame.K_p:
            self.paused = not self.paused
        elif event.key == pygame.K_r:
            self.initialize_game()

    # ─────────────────────────────────────────────────────────
    #  FLOWCHART STEP: Move Snake
    #  Add a new head in the current direction, remove the tail.
    # ─────────────────────────────────────────────────────────
    def move_snake(self):
        # Apply any buffered direction change
        self.direction = self.next_direction

        head_col, head_row = self.snake[0]   # current head position
        dc, dr = self.direction              # direction delta

        # Calculate where the new head will be
        new_head = (head_col + dc, head_row + dr)

        # Insert new head at the front of the list
        self.snake.insert(0, new_head)

        # Remove the last segment (tail) — net effect: snake moves forward
        self.snake.pop()

    # ─────────────────────────────────────────────────────────
    #  FLOWCHART STEP: Did Snake Eat Food?
    # ─────────────────────────────────────────────────────────
    def did_snake_eat_food(self):
        # True if the head is now on the same cell as the food
        return self.snake[0] == self.food

    # ─────────────────────────────────────────────────────────
    #  FLOWCHART STEP: Increase Length
    #  Duplicate the tail segment so the snake grows by 1.
    # ─────────────────────────────────────────────────────────
    def increase_length(self):
        self.snake.append(self.snake[-1])

    # ─────────────────────────────────────────────────────────
    #  FLOWCHART STEP: Increase Score
    # ─────────────────────────────────────────────────────────
    def increase_score(self):
        self.score += 1
        if self.score > self.hi_score:
            self.hi_score = self.score   # update the all-time best

    # ─────────────────────────────────────────────────────────
    #  FLOWCHART STEP: Collision Detected? (Wall or Self)
    # ─────────────────────────────────────────────────────────
    def collision_detected(self):
        head_col, head_row = self.snake[0]

        # Hit a wall?
        if head_col < 0 or head_col >= COLS:
            return True
        if head_row < 0 or head_row >= ROWS:
            return True

        # Hit its own body?
        if self.snake[0] in self.snake[1:]:
            return True

        return False   # no collision — all clear!


    # ─────────────────────────────────────────────────────────
    #  DRAWING HELPERS
    #  These handle all the visuals — called from run() each frame.
    # ─────────────────────────────────────────────────────────

    def _draw_grid(self):
        """Draw faint grid lines across the play area."""
        for col in range(COLS + 1):
            pygame.draw.line(self.screen, GRID_COLOUR,
                             (col * CELL, GRID_TOP),
                             (col * CELL, GRID_TOP + ROWS * CELL))
        for row in range(ROWS + 1):
            pygame.draw.line(self.screen, GRID_COLOUR,
                             (0,        GRID_TOP + row * CELL),
                             (WINDOW_W, GRID_TOP + row * CELL))

    def _draw_snake_segments(self, snake, direction):
        """
        Draw every segment of the snake.
        Wild Wiggle effect: each segment is nudged by a sine/cosine
        wave that travels down the body.
        """
        n = len(snake)

        for i, (col, row) in enumerate(snake):
            # Convert grid position to pixel centre of the cell
            cx = col * CELL + CELL // 2
            cy = GRID_TOP + row * CELL + CELL // 2

            # Apply wiggle offset to all segments except the head
            if i > 0:
                wdx, wdy = wiggle_offset(i, self.tick)
            else:
                wdx, wdy = 0, 0   # head stays in place

            # Segments get slightly smaller toward the tail
            radius = int(CELL * 0.44 - i * 0.08)
            radius = max(radius, int(CELL * 0.20))   # minimum size

            # Colour fades from BODY_COLOUR toward the background
            if i == 0:
                colour = HEAD_COLOUR
            else:
                t = i / max(n - 1, 1)
                colour = lerp_colour(BODY_COLOUR, BG_COLOUR, t * 0.6)

            # Draw a soft shadow behind each segment
            shadow = pygame.Surface((radius * 2 + 6, radius * 2 + 6), pygame.SRCALPHA)
            pygame.draw.circle(shadow, (0, 0, 0, 55),
                               (radius + 3, radius + 3), radius + 2)
            self.screen.blit(shadow, (cx + wdx - radius - 3, cy + wdy - radius - 3))

            # Draw the segment circle
            pygame.draw.circle(self.screen, colour,
                               (int(cx + wdx), int(cy + wdy)), radius)

            # Draw eyes on the head only
            if i == 0:
                self._draw_eyes(cx, cy, radius, direction)

    def _draw_eyes(self, cx, cy, radius, direction):
        """Draw two small eyes on the snake's head, facing the direction of travel."""
        dx, dy = direction
        perp_x, perp_y = -dy, dx   # perpendicular to direction
        off   = radius * 0.42
        eye_r = max(3, radius // 4)

        for side in (-1, 1):   # left eye and right eye
            ex = int(cx + dx * off * 0.6 + perp_x * off * side)
            ey = int(cy + dy * off * 0.6 + perp_y * off * side)
            pygame.draw.circle(self.screen, (255, 255, 255), (ex, ey), eye_r)       # white
            pygame.draw.circle(self.screen, ( 20,  20,  20), (ex, ey), eye_r // 2) # pupil

    def _draw_food_dot(self, food_pos):
        """Draw the pulsing food circle with a glow and shine highlight."""
        col, row = food_pos
        cx = col * CELL + CELL // 2
        cy = GRID_TOP + row * CELL + CELL // 2

        # Outer glow — a transparent circle that pulses
        glow_r = int(pulse_radius(CELL * 0.55, self.tick, amp=4))
        glow   = pygame.Surface((glow_r * 2, glow_r * 2), pygame.SRCALPHA)
        alpha  = int(50 + 30 * math.sin(self.tick * 0.06))
        pygame.draw.circle(glow, (*FOOD_COLOUR, alpha), (glow_r, glow_r), glow_r)
        self.screen.blit(glow, (cx - glow_r, cy - glow_r))

        # Inner food circle — also pulses (slightly different speed)
        food_r = int(pulse_radius(CELL * 0.30, self.tick, amp=2))
        pygame.draw.circle(self.screen, FOOD_COLOUR, (cx, cy), food_r)

        # Small white highlight to make it look shiny
        shine_r = max(2, food_r // 3)
        pygame.draw.circle(self.screen, (220, 235, 255),
                           (cx - food_r // 3, cy - food_r // 3), shine_r)

    def draw_hud(self):
        """Draw the info bar at the top: score, best score, key hints."""
        pygame.draw.line(self.screen, GRID_COLOUR,
                         (0, HUD_H - 1), (WINDOW_W, HUD_H - 1), 2)

        self.screen.blit(
            self.font_md.render(f"Score: {self.score}", True, SCORE_COLOUR), (12, 8))
        self.screen.blit(
            self.font_sm.render(f"Best: {self.hi_score}", True, TEXT_COLOUR), (12, 38))

        hint = self.font_xs.render(
            "← ↑ → ↓  Arrow Keys   |   P = Pause   |   R = Restart",
            True, GRID_COLOUR)
        self.screen.blit(hint, (WINDOW_W - hint.get_width() - 10, 22))

    def draw_overlay(self, title, subtitle, colour=TEXT_COLOUR, show_restart_btn=False):
        """Semi-transparent overlay shown for GAME OVER or PAUSED."""
        # Dark transparent layer over the whole screen
        overlay = pygame.Surface((WINDOW_W, WINDOW_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 165))
        self.screen.blit(overlay, (0, 0))

        title_surf = self.font_lg.render(title, True, colour)
        sub_surf   = self.font_sm.render(subtitle, True, TEXT_COLOUR)

        self.screen.blit(title_surf,
                         (WINDOW_W // 2 - title_surf.get_width() // 2, WINDOW_H // 2 - 110))
        self.screen.blit(sub_surf,
                         (WINDOW_W // 2 - sub_surf.get_width() // 2,   WINDOW_H // 2 - 50))

        if show_restart_btn:
            self.restart_btn.draw(self.screen)
            key_hint = self.font_xs.render("or press  R", True, GRID_COLOUR)
            self.screen.blit(key_hint,
                             (WINDOW_W // 2 - key_hint.get_width() // 2, 448))


    # ─────────────────────────────────────────────────────────
    #  MAIN GAME LOOP  ← the heart of the program
    #  Runs 60 times per second but only moves the snake every
    #  SPEED frames, so animation stays smooth while the snake
    #  moves at a comfortable pace.
    # ─────────────────────────────────────────────────────────
    def run(self):
        while True:
            self.tick += 1   # advance animation timer every frame

            # ── 1. Collect input ──────────────────────────────
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    self.get_keyboard_input(event)
                # Click PLAY AGAIN button on Game Over screen
                if self.game_over and self.restart_btn.is_clicked(event):
                    self.initialize_game()

            # ── 2. Update game state (skip if paused/over) ────
            if not self.game_over and not self.paused:
                self.move_tick += 1

                # Only move the snake when the tick counter reaches SPEED
                if self.move_tick >= SPEED:
                    self.move_tick = 0   # reset counter for next move

                    # ── FLOWCHART: Move Snake ──────────────────
                    self.move_snake()

                    # ── FLOWCHART: Did Snake Eat Food? ─────────
                    if self.did_snake_eat_food():
                        # YES → grow + score + new food
                        self.increase_length()
                        self.increase_score()
                        self.spawn_food()
                    else:
                        # NO → check for collision
                        if self.collision_detected():
                            self.game_over = True   # → GAME OVER screen

            # ── 3. Draw everything ────────────────────────────
            self.screen.fill(BG_COLOUR)     # clear to background colour
            self._draw_grid()
            self._draw_food_dot(self.food)
            self._draw_snake_segments(self.snake, self.direction)
            self.draw_hud()

            # Overlay screens on top when needed
            if self.game_over:
                self.draw_overlay(
                    "GAME OVER",
                    f"Score: {self.score}     Best: {self.hi_score}",
                    colour=OVER_COLOUR,
                    show_restart_btn=True,
                )
            elif self.paused:
                self.draw_overlay("PAUSED", "Press P to resume")

            pygame.display.flip()    # push everything to the screen
            self.clock.tick(FPS)     # wait so we don't exceed 60 fps


# ─────────────────────────────────────────────────────────────
#  ENTRY POINT — this runs when you execute the file directly
# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    game = SnakeGame()
