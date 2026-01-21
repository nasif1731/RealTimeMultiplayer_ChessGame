import pygame
import subprocess
import sys

# Initialize Pygame
pygame.init()
screen = pygame.display.set_mode((400, 300))
pygame.display.set_caption("Chess Game Launcher")

# Colors
WHITE = (255, 255, 255)
GRAY = (100, 100, 100)
DARK_GRAY = (50, 50, 50)

# Fonts
font = pygame.font.SysFont(None, 40)

# Button class
class Button:
    def __init__(self, text, y, action):
        self.text = text
        self.rect = pygame.Rect(100, y, 200, 50)
        self.action = action

    def draw(self):
        pygame.draw.rect(screen, GRAY, self.rect)
        label = font.render(self.text, True, WHITE)
        label_rect = label.get_rect(center=self.rect.center)
        screen.blit(label, label_rect)

    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)

# Actions
def launch_client():
    subprocess.Popen([sys.executable, "client.py"])

def launch_spectator():
    game_id = input("Enter Game ID to Spectate: ").strip()
    subprocess.Popen([sys.executable, "spectator.py"], stdin=subprocess.PIPE).communicate(f"{game_id}\n".encode())

# Buttons
buttons = [
    Button("Start Game", 80, launch_client),
    Button("View Game", 160, launch_spectator),
]

# Main loop
running = True
while running:
    screen.fill(DARK_GRAY)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.MOUSEBUTTONDOWN:
            for button in buttons:
                if button.is_clicked(event.pos):
                    button.action()

    for button in buttons:
        button.draw()

    pygame.display.flip()

pygame.quit()
