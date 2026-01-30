# Slodova Island - A 2D Endless Runner Platformer
# Requirements: pygame
# Install with: pip install pygame

import pygame
import random
import sys
import json
import os
from collections import deque

# Initialize Pygame
pygame.init()

# Constants
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 700
FPS = 60

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GREEN = (50, 200, 50)
BLUE = (100, 150, 255)
RED = (255, 50, 50)
YELLOW = (255, 255, 0)
DARK_BLUE = (20, 50, 100)
BROWN = (139, 69, 19)

# Player constants
PLAYER_WIDTH = 40
PLAYER_HEIGHT = 50
PLAYER_SPEED = 5
JUMP_STRENGTH = 15
GRAVITY = 0.8

# Platform constants
PLATFORM_HEIGHT = 20
PLATFORM_MIN_WIDTH = 150
PLATFORM_MAX_WIDTH = 300
PLATFORM_GAP_MIN = 60
PLATFORM_GAP_MAX = 150
PLATFORM_Y_MIN = 450
PLATFORM_Y_MAX = 550
PLATFORM_Y_VARIANCE = 60  # Max height difference between consecutive platforms

# River level (Odra River)
RIVER_LEVEL = 600

# Drink constants
DRINK_SIZE = 20
DRINK_SPAWN_CHANCE = 0.7
DRINK_EDGE_MARGIN = 50  # Minimum distance from platform edges

# High score file
HIGH_SCORE_FILE = "high_score.json"


class DelayedAction:
    """Represents a delayed input action for the drunk effect."""

    def __init__(self, action, delay_ms):
        self.action = action  # 'left', 'right', or 'jump'
        self.execute_time = pygame.time.get_ticks() + delay_ms


class Player:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.width = PLAYER_WIDTH
        self.height = PLAYER_HEIGHT
        self.vel_x = 0
        self.vel_y = 0
        self.acceleration = 0  # Drunk effect: changes acceleration
        self.on_ground = False
        self.drunk_level = 0
        self.delayed_actions = deque()

    def handle_input(self, keys):
        """Handle player input with drunk effects."""
        current_time = pygame.time.get_ticks()

        # Process delayed actions
        while (
            self.delayed_actions
            and self.delayed_actions[0].execute_time <= current_time
        ):
            action = self.delayed_actions.popleft()
            self._execute_action(action.action)

        # Handle new inputs
        if keys[pygame.K_LEFT]:
            self._queue_action("left")
        if keys[pygame.K_RIGHT]:
            self._queue_action("right")
        if keys[pygame.K_SPACE] and self.on_ground:
            self._queue_action("jump")

    def _queue_action(self, action):
        """Queue an action with potential delay based on drunk level."""
        # A. Input Delay (Lag) - only happens randomly based on drunk level
        # Extended medium difficulty: drunk_level * 2% (so level 1 = 2%, level 10 = 20%, level 25 = 50%)
        if random.random() < (self.drunk_level * 0.02):
            # Apply a random delay
            delay_ms = random.randint(50, self.drunk_level * 50)
            self.delayed_actions.append(DelayedAction(action, delay_ms))
        else:
            # Execute immediately
            self._execute_action(action)

    def _execute_action(self, action):
        """Execute a queued action with drunk effects."""
        if action == "left":
            # C. Random Reversed Movement (Stumble) - reduced chance
            # Chance: drunk_level * 0.3% (extended medium difficulty)
            if random.random() < (self.drunk_level * 0.003):
                # Stumble: move right instead of left
                self._move_right()
            else:
                self._move_left()
        elif action == "right":
            # C. Random Reversed Movement (Stumble) - reduced chance
            if random.random() < (self.drunk_level * 0.003):
                # Stumble: move left instead of right
                self._move_left()
            else:
                self._move_right()
        elif action == "jump":
            self.jump()

    def _move_left(self):
        """Move left with acceleration changes based on drunk level."""
        # B. Changed from jitter to acceleration changes
        # Add random acceleration variance based on drunk level (accumulate, don't replace)
        accel_change = random.uniform(-self.drunk_level * 0.1, self.drunk_level * 0.1)
        self.acceleration += accel_change
        self.x -= PLAYER_SPEED

    def _move_right(self):
        """Move right with acceleration changes based on drunk level."""
        # B. Changed from jitter to acceleration changes
        accel_change = random.uniform(-self.drunk_level * 0.1, self.drunk_level * 0.1)
        self.acceleration += accel_change
        self.x += PLAYER_SPEED

    def jump(self):
        """Make the player jump."""
        if self.on_ground:
            self.vel_y = -JUMP_STRENGTH
            self.on_ground = False

    def update(self, platforms):
        """Update player physics and collisions."""
        # Apply acceleration from drunk effect
        self.x += self.acceleration
        # Decay acceleration over time for smooth effect
        self.acceleration *= 0.9

        # Apply gravity
        self.vel_y += GRAVITY
        self.y += self.vel_y

        # Check platform collisions
        self.on_ground = False
        player_rect = pygame.Rect(self.x, self.y, self.width, self.height)

        for platform in platforms:
            platform_rect = pygame.Rect(
                platform.x, platform.y, platform.width, platform.height
            )

            if player_rect.colliderect(platform_rect):
                # Landing on top of platform
                if self.vel_y > 0:  # Only when falling down
                    # Check if player's bottom is near the platform top
                    if (
                        player_rect.bottom >= platform_rect.top
                        and player_rect.top < platform_rect.top
                    ):
                        self.y = platform.y - self.height
                        self.vel_y = 0
                        self.on_ground = True
                        break  # Stop checking other platforms once landed

    def collect_drink(self):
        """Increase drunk level when collecting a drink."""
        self.drunk_level += 1

    def is_in_river(self):
        """Check if player has fallen into the Odra River."""
        return self.y > RIVER_LEVEL

    def draw(self, screen, camera_x):
        """Draw the player."""
        screen_x = self.x - camera_x
        pygame.draw.rect(screen, RED, (screen_x, self.y, self.width, self.height))
        # Draw eyes
        eye_y = self.y + 15
        pygame.draw.circle(screen, WHITE, (int(screen_x + 12), eye_y), 5)
        pygame.draw.circle(screen, WHITE, (int(screen_x + 28), eye_y), 5)
        pygame.draw.circle(screen, BLACK, (int(screen_x + 12), eye_y), 2)
        pygame.draw.circle(screen, BLACK, (int(screen_x + 28), eye_y), 2)


class Platform:
    def __init__(self, x, y, width):
        self.x = x
        self.y = y
        self.width = width
        self.height = PLATFORM_HEIGHT

    def is_off_screen(self, camera_x):
        """Check if platform is too far off screen to be relevant."""
        return self.x + self.width < camera_x - 200

    def draw(self, screen, camera_x):
        """Draw the platform."""
        screen_x = self.x - camera_x
        pygame.draw.rect(screen, GREEN, (screen_x, self.y, self.width, self.height))
        # Add some detail
        pygame.draw.rect(screen, BROWN, (screen_x, self.y, self.width, 5))


class Drink:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.size = DRINK_SIZE
        self.collected = False
        # Random drink color (different types of drinks)
        self.color = random.choice([YELLOW, (255, 165, 0), (200, 200, 0)])

    def is_off_screen(self, camera_x):
        """Check if drink is too far off screen to be relevant."""
        return self.x + self.size < camera_x - 200

    def check_collision(self, player):
        """Check if player collects this drink."""
        drink_rect = pygame.Rect(self.x, self.y, self.size, self.size)
        player_rect = pygame.Rect(player.x, player.y, player.width, player.height)

        if drink_rect.colliderect(player_rect) and not self.collected:
            self.collected = True
            return True
        return False

    def draw(self, screen, camera_x):
        """Draw the drink."""
        if not self.collected:
            screen_x = self.x - camera_x
            # Draw a bottle/glass shape
            pygame.draw.rect(
                screen, self.color, (screen_x, self.y, self.size, self.size)
            )
            pygame.draw.rect(screen, BLACK, (screen_x, self.y, self.size, self.size), 2)
            # Label
            pygame.draw.circle(
                screen,
                WHITE,
                (int(screen_x + self.size / 2), int(self.y + self.size / 2)),
                3,
            )


class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Slodova Island")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)

        self.reset_game()

    def reset_game(self):
        """Reset the game state."""
        self.player = Player(100, 300)
        self.platforms = []
        self.drinks = []
        self.base_score = 0  # Base distance score
        self.bonus_score = 0  # Bonus from multiplier on new points
        self.last_distance = 0  # Track last distance for incremental scoring
        self.score_multiplier = 1.0
        self.game_over = False
        self.camera_x = 0
        self.high_score = self.load_high_score()
        self.show_quit_confirmation = False

        # Create initial platforms
        self._create_initial_platforms()

    def _create_initial_platforms(self):
        """Create the starting platforms."""
        # Starting platform
        self.platforms.append(Platform(0, 500, 500))

        # Generate initial platforms
        last_x = 500
        last_y = 500
        for _ in range(10):
            gap = random.randint(PLATFORM_GAP_MIN, PLATFORM_GAP_MAX)
            width = random.randint(PLATFORM_MIN_WIDTH, PLATFORM_MAX_WIDTH)
            # Keep height variation reasonable
            y_min = max(PLATFORM_Y_MIN, last_y - PLATFORM_Y_VARIANCE)
            y_max = min(PLATFORM_Y_MAX, last_y + PLATFORM_Y_VARIANCE)
            y = random.randint(y_min, y_max)
            self.platforms.append(Platform(last_x + gap, y, width))
            last_x = last_x + gap + width
            last_y = y

    def _generate_platform(self):
        """Generate a new platform ahead of the player."""
        if self.platforms:
            last_platform = self.platforms[-1]
            gap = random.randint(PLATFORM_GAP_MIN, PLATFORM_GAP_MAX)
            width = random.randint(PLATFORM_MIN_WIDTH, PLATFORM_MAX_WIDTH)
            # Keep height variation reasonable relative to last platform
            y_min = max(PLATFORM_Y_MIN, last_platform.y - PLATFORM_Y_VARIANCE)
            y_max = min(PLATFORM_Y_MAX, last_platform.y + PLATFORM_Y_VARIANCE)
            y = random.randint(y_min, y_max)
            new_x = last_platform.x + last_platform.width + gap

            new_platform = Platform(new_x, y, width)
            self.platforms.append(new_platform)

            # Randomly spawn a drink on this platform (not near edges)
            if random.random() < DRINK_SPAWN_CHANCE and width > (
                DRINK_EDGE_MARGIN * 2 + DRINK_SIZE
            ):
                # Ensure drink spawns away from platform edges
                min_x = new_x + DRINK_EDGE_MARGIN
                max_x = new_x + width - DRINK_EDGE_MARGIN - DRINK_SIZE
                if max_x > min_x:
                    drink_x = random.randint(min_x, max_x)
                    drink_y = y - DRINK_SIZE - 5
                    self.drinks.append(Drink(drink_x, drink_y))

    def update(self):
        """Update game logic."""
        if self.game_over:
            return

        # Update camera to follow player (keep player centered-ish)
        self.camera_x = self.player.x - SCREEN_WIDTH // 3

        # Update score - only multiply newly earned points
        current_distance = int(self.player.x / 10)
        if current_distance > self.last_distance:
            new_points = current_distance - self.last_distance
            self.base_score += new_points
            self.bonus_score += int(new_points * (self.score_multiplier - 1.0))
            self.last_distance = current_distance

        # Handle input
        keys = pygame.key.get_pressed()
        self.player.handle_input(keys)

        # Update player
        self.player.update(self.platforms)

        # Check if player fell into the river
        if self.player.is_in_river():
            self.game_over = True

        # Remove off-screen platforms
        self.platforms = [
            p for p in self.platforms if not p.is_off_screen(self.camera_x)
        ]

        # Generate new platforms ahead of the player
        if (
            not self.platforms
            or self.platforms[-1].x < self.camera_x + SCREEN_WIDTH + 500
        ):
            self._generate_platform()

        # Update drinks
        for drink in self.drinks:
            if drink.check_collision(self.player):
                self.score_multiplier += 0.2
                self.player.collect_drink()

        # Update high score
        total_score = self.base_score + self.bonus_score
        if total_score > self.high_score:
            self.high_score = total_score
            self.save_high_score(self.high_score)

        # Remove off-screen or collected drinks
        self.drinks = [d for d in self.drinks if not d.is_off_screen(self.camera_x)]

    def draw(self):
        """Draw everything."""
        # Sky
        self.screen.fill(BLUE)

        # Odra River
        pygame.draw.rect(
            self.screen,
            DARK_BLUE,
            (0, RIVER_LEVEL, SCREEN_WIDTH, SCREEN_HEIGHT - RIVER_LEVEL),
        )

        # Draw platforms
        for platform in self.platforms:
            platform.draw(self.screen, self.camera_x)

        # Draw drinks
        for drink in self.drinks:
            drink.draw(self.screen, self.camera_x)

        # Draw player
        self.player.draw(self.screen, self.camera_x)

        # Draw HUD
        self._draw_hud()

        # Draw game over screen
        if self.game_over:
            self._draw_game_over()

        # Draw quit confirmation
        if self.show_quit_confirmation:
            self._draw_quit_confirmation()

        pygame.display.flip()

    def _draw_hud(self):
        """Draw the heads-up display."""
        # Distance
        distance_text = self.font.render(f"Distance: {self.base_score}", True, WHITE)
        self.screen.blit(distance_text, (10, 10))

        # Multiplier
        multiplier_text = self.font.render(
            f"Multiplier: x{self.score_multiplier:.1f}", True, YELLOW
        )
        self.screen.blit(multiplier_text, (10, 50))

        # Current Score (base + bonus)
        total_score = self.base_score + self.bonus_score
        score_text = self.font.render(f"Score: {total_score}", True, WHITE)
        self.screen.blit(score_text, (10, 90))

        # Bonus Score
        bonus_text = self.small_font.render(f"Bonus: +{self.bonus_score}", True, YELLOW)
        self.screen.blit(bonus_text, (10, 130))

        # High Score
        high_score_text = self.small_font.render(
            f"High Score: {self.high_score}", True, (255, 215, 0)
        )
        self.screen.blit(high_score_text, (10, 160))

        # Drunk Level
        drunk_text = self.small_font.render(
            f"Drunk Level: {self.player.drunk_level}", True, RED
        )
        self.screen.blit(drunk_text, (10, 190))

        # Warning
        if self.player.drunk_level > 10:
            warning_text = self.small_font.render(
                "Controls getting unstable!", True, RED
            )
            self.screen.blit(warning_text, (SCREEN_WIDTH // 2 - 100, 10))

    def _draw_game_over(self):
        """Draw the game over screen."""
        # Semi-transparent overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.set_alpha(180)
        overlay.fill(BLACK)
        self.screen.blit(overlay, (0, 0))

        # Game Over text
        game_over_text = self.font.render("GAME OVER", True, RED)
        text_rect = game_over_text.get_rect(
            center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 100)
        )
        self.screen.blit(game_over_text, text_rect)

        # You fell into the Odra River!
        river_text = self.font.render("You fell into the Odra River!", True, WHITE)
        river_rect = river_text.get_rect(
            center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 50)
        )
        self.screen.blit(river_text, river_rect)

        # Final score
        final_score = self.base_score + self.bonus_score
        score_text = self.font.render(f"Final Score: {final_score}", True, YELLOW)
        score_rect = score_text.get_rect(
            center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 20)
        )
        self.screen.blit(score_text, score_rect)

        # High Score
        if final_score >= self.high_score:
            new_high_text = self.font.render("NEW HIGH SCORE!", True, (255, 215, 0))
            new_high_rect = new_high_text.get_rect(
                center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 20)
            )
            self.screen.blit(new_high_text, new_high_rect)
        else:
            high_score_text = self.small_font.render(
                f"High Score: {self.high_score}", True, (255, 215, 0)
            )
            high_score_rect = high_score_text.get_rect(
                center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 10)
            )
            self.screen.blit(high_score_text, high_score_rect)

        # Distance
        distance_text = self.small_font.render(
            f"Distance: {self.base_score}", True, WHITE
        )
        distance_rect = distance_text.get_rect(
            center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 60)
        )
        self.screen.blit(distance_text, distance_rect)

        # Bonus
        bonus_text = self.small_font.render(f"Bonus: +{self.bonus_score}", True, YELLOW)
        bonus_rect = bonus_text.get_rect(
            center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 85)
        )
        self.screen.blit(bonus_text, bonus_rect)

        # Multiplier
        mult_text = self.small_font.render(
            f"Multiplier: x{self.score_multiplier:.1f}", True, WHITE
        )
        mult_rect = mult_text.get_rect(
            center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 110)
        )
        self.screen.blit(mult_text, mult_rect)

        # Restart instructions
        restart_text = self.small_font.render(
            "Press R to Restart or ESC to Quit", True, WHITE
        )
        restart_rect = restart_text.get_rect(
            center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 160)
        )
        self.screen.blit(restart_text, restart_rect)

    def _draw_quit_confirmation(self):
        """Draw quit confirmation dialog."""
        # Semi-transparent overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.set_alpha(200)
        overlay.fill(BLACK)
        self.screen.blit(overlay, (0, 0))

        # Confirmation box
        box_width = 500
        box_height = 200
        box_x = (SCREEN_WIDTH - box_width) // 2
        box_y = (SCREEN_HEIGHT - box_height) // 2
        pygame.draw.rect(
            self.screen, (40, 40, 40), (box_x, box_y, box_width, box_height)
        )
        pygame.draw.rect(self.screen, WHITE, (box_x, box_y, box_width, box_height), 3)

        # Text
        quit_text = self.font.render("Are you sure you want to quit?", True, WHITE)
        quit_rect = quit_text.get_rect(
            center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 30)
        )
        self.screen.blit(quit_text, quit_rect)

        # Instructions
        yes_text = self.small_font.render("Press Y to Quit", True, GREEN)
        yes_rect = yes_text.get_rect(
            center=(SCREEN_WIDTH // 2 - 80, SCREEN_HEIGHT // 2 + 40)
        )
        self.screen.blit(yes_text, yes_rect)

        no_text = self.small_font.render("Press N to Continue", True, RED)
        no_rect = no_text.get_rect(
            center=(SCREEN_WIDTH // 2 + 90, SCREEN_HEIGHT // 2 + 40)
        )
        self.screen.blit(no_text, no_rect)

    def load_high_score(self):
        """Load high score from file."""
        try:
            if os.path.exists(HIGH_SCORE_FILE):
                with open(HIGH_SCORE_FILE, "r") as f:
                    data = json.load(f)
                    return data.get("high_score", 0)
        except Exception:
            pass
        return 0

    def save_high_score(self, score):
        """Save high score to file."""
        try:
            with open(HIGH_SCORE_FILE, "w") as f:
                json.dump({"high_score": score}, f)
        except Exception:
            pass

    def run(self):
        """Main game loop."""
        running = True

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.show_quit_confirmation = True
                elif event.type == pygame.KEYDOWN:
                    if self.show_quit_confirmation:
                        # Handle quit confirmation
                        if event.key == pygame.K_y:
                            running = False
                        elif event.key == pygame.K_n:
                            self.show_quit_confirmation = False
                    else:
                        # Normal game controls
                        if event.key == pygame.K_ESCAPE:
                            self.show_quit_confirmation = True
                        elif event.key == pygame.K_r and self.game_over:
                            self.reset_game()

            # Only update game if not showing quit confirmation
            if not self.show_quit_confirmation:
                self.update()

            self.draw()
            self.clock.tick(FPS)

        pygame.quit()
        sys.exit()


def main():
    """Entry point for the game."""
    game = Game()
    game.run()


if __name__ == "__main__":
    main()
