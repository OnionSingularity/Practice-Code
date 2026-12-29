import pygame

WIDTH, HEIGHT = 1280, 720
BASE_Y = 600
PEG_X = [240, 640, 1040]
PEG_HEIGHT = 300
DISK_H = 34
NUM_DISKS = 7

# Index = disk size: 0 is the smallest (violet), 6 is the largest (red)
COLORS = [
    (148, 0, 211),   # violet
    (75, 0, 130),    # indigo
    (0, 90, 255),    # blue
    (0, 180, 70),    # green
    (255, 220, 0),   # yellow
    (255, 135, 0),   # orange
    (230, 30, 30),   # red
]


def new_game():
    # Each tower is a list from bottom to top
    return [list(range(NUM_DISKS - 1, -1, -1)), [], []]


def disk_width(size):
    return 80 + size * 40


def disk_rect(size, center_x, level):
    rect = pygame.Rect(0, 0, disk_width(size), DISK_H)
    rect.midbottom = (center_x, BASE_Y - level * DISK_H)
    return rect


def nearest_peg(x):
    return min(range(3), key=lambda i: abs(PEG_X[i] - x))


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Tower of Hanoi")
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 40)
    big_font = pygame.font.Font(None,    72)

    towers = new_game()
    moves = 0
    held = None          # size of the disk being dragged
    source = 0           # tower it came from
    offset = (0, 0)      # mouse position relative to the disk center
    running = True

    while running:
        won = len(towers[2]) == NUM_DISKS

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                towers, moves, held = new_game(), 0, None

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if held is None and not won:
                    for i, tower in enumerate(towers):
                        if not tower:
                            continue
                        rect = disk_rect(tower[-1], PEG_X[i], len(tower) - 1)
                        if rect.collidepoint(event.pos):
                            held = tower.pop()
                            source = i
                            offset = (event.pos[0] - rect.centerx,
                                      event.pos[1] - rect.centery)
                            break

            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                if held is not None:
                    target = nearest_peg(event.pos[0] - offset[0])
                    legal = not towers[target] or towers[target][-1] > held
                    if not legal:
                        target = source
                    towers[target].append(held)
                    if target != source:
                        moves += 1
                    held = None

        screen.fill((30, 30, 40))

        # Base and pegs
        pygame.draw.rect(screen, (150, 110, 70), (60, BASE_Y, WIDTH - 120, 20))
        for x in PEG_X:
            pygame.draw.rect(screen, (150, 110, 70),
                             (x - 8, BASE_Y - PEG_HEIGHT, 16, PEG_HEIGHT))

        # Disks resting on towers
        for i, tower in enumerate(towers):
            for level, size in enumerate(tower):
                pygame.draw.rect(screen, COLORS[size],
                                 disk_rect(size, PEG_X[i], level),
                                 border_radius=12)

        # Disk being dragged
        if held is not None:
            mx, my = pygame.mouse.get_pos()
            rect = pygame.Rect(0, 0, disk_width(held), DISK_H)
            rect.center = (mx - offset[0], my - offset[1])
            pygame.draw.rect(screen, COLORS[held], rect, border_radius=12)

        text = font.render(
            f"Moves: {moves}   Minimum: {2 ** NUM_DISKS - 1}   R = restart",
            True, "white")
        screen.blit(text, (40, 30))

        if len(towers[2]) == NUM_DISKS:
            msg = big_font.render(f"You win in {moves} moves!", True, "white")
            screen.blit(msg, msg.get_rect(center=(WIDTH // 2, 150)))

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()


if __name__ == "__main__":
    main()