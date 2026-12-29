import csv
import os
import statistics

import pygame

WIDTH, HEIGHT = 1280, 720
BASE_Y = 600
PEG_X = [240, 640, 1040]
PEG_HEIGHT = 300
DISK_H = 34
NUM_DISKS = 7
CLEAR_Y = BASE_Y - PEG_HEIGHT - DISK_H   # a disk this high has cleared the pegs
PLAYBACK = 1.0                       # 1.0 = as fast as you moved, 2.0 = twice as fast
FRAME_MS = 1000 / 60                 # length of one frame in milliseconds
DEFAULT_STYLE = (180, 1200)          # arc peak and duration with no recording
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "mouse_data.csv")   # written by test.py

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


def plan_solution(towers):
    # List the (from, to) moves that finish the puzzle from any position
    peg_of = {size: i for i, tower in enumerate(towers) for size in tower}
    steps = []

    def move_stack(size, target):
        # Get disk `size` and every smaller disk onto `target`
        if size < 0:
            return
        start = peg_of[size]
        if start == target:
            move_stack(size - 1, target)
            return
        spare = 3 - start - target           # the third peg
        move_stack(size - 1, spare)          # clear the smaller disks away
        steps.append((start, target))        # move this disk
        peg_of[size] = target
        move_stack(size - 1, target)         # put the smaller disks back on it

    move_stack(NUM_DISKS - 1, 2)
    return steps


def make_path(start, end, peak):
    # Points for one move: slide up off the peg, swing in an arc, slide down.
    # `peak` is the height (screen y) of the top of the arc.
    start, end = pygame.Vector2(start), pygame.Vector2(end)
    off = pygame.Vector2(start.x, CLEAR_Y)   # where the disk leaves its peg
    on = pygame.Vector2(end.x, CLEAR_Y)      # where it meets the next peg
    # the curve reaches 3/4 of the way to its control points
    lift = pygame.Vector2(0, -max(0, CLEAR_Y - peak) / 0.75)

    points = [start.lerp(off, i / 20) for i in range(20)]
    for i in range(40):                      # a Bezier curve from off to on
        t = i / 40
        u = 1 - t
        points.append(off * u ** 3 + (off + lift) * (3 * u * u * t)
                      + (on + lift) * (3 * u * t * t) + on * t ** 3)
    points += [on.lerp(end, i / 20) for i in range(21)]
    return points


def path_length(points):
    return sum(a.distance_to(b) for a, b in zip(points, points[1:]))


def point_along(points, distance):
    # The position this many pixels along the path
    for a, b in zip(points, points[1:]):
        step = a.distance_to(b)
        if step and distance <= step:
            return a.lerp(b, distance / step)
        distance -= step
    return points[-1]


def ease(t):
    # Start gently, speed up, then settle gently, the way a hand moves
    return t * t * t * (10 - 15 * t + 6 * t * t)


def move_styles():
    # The typical arc height and duration of your recorded moves,
    # for each (from_peg, to_peg). Wobbles and detours are left out.
    if not os.path.exists(DATA_FILE):
        return {}
    drags = {}
    with open(DATA_FILE, newline="") as f:
        for row in csv.DictReader(f):
            key = (row["session"], row["drag"],
                   int(row["from_peg"]), int(row["to_peg"]))
            drags.setdefault(key, []).append(
                (float(row["t_ms"]), float(row["disk_y"])))
    moves = {}
    for key, drag in drags.items():
        peak = min(y for _, y in drag)       # smallest y is the highest point
        moves.setdefault(key[2:], []).append((peak, drag[-1][0]))
    return {pair: (statistics.median(p for p, _ in found),
                   statistics.median(t for _, t in found))
            for pair, found in moves.items()}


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

    solving = False      # True while the game is solving itself
    steps = []           # moves the solver still has to make
    flying = None        # size of the disk the solver is moving
    pos = pygame.Vector2()   # center of that disk
    path = []            # points along the current move's arc
    duration = 0         # how long that move takes, in milliseconds
    elapsed = 0          # milliseconds since that move started
    styles = move_styles()
    dest = 0             # tower it is heading to

    while running:
        won = len(towers[2]) == NUM_DISKS

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                towers, moves, held = new_game(), 0, None
                solving, steps, flying = False, [], None

            elif event.type == pygame.KEYDOWN and event.key == pygame.K_d:
                if not solving and not won:
                    if held is not None:         # put a dragged disk back first
                        towers[source].append(held)
                        held = None
                    steps = plan_solution(towers)
                    solving = True

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if held is None and not won and not solving:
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

        # Auto-solve animation
        if solving:
            if flying is None:
                if steps:                        # lift the next disk
                    start, dest = steps.pop(0)
                    level = len(towers[start]) - 1
                    flying = towers[start].pop()
                    pos.update(disk_rect(flying, PEG_X[start], level).center)
                    landing = disk_rect(flying, PEG_X[dest], len(towers[dest]))
                    peak, duration = styles.get((start, dest), DEFAULT_STYLE)
                    path = make_path(pos, landing.center, peak)
                    elapsed = 0
                else:
                    solving = False
            else:
                elapsed += FRAME_MS * PLAYBACK
                done = min(1, elapsed / duration)
                pos.update(point_along(path, ease(done) * path_length(path)))
                if done >= 1:                    # landed
                    towers[dest].append(flying)
                    flying = None
                    moves += 1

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

        # Disk being moved by the solver
        if flying is not None:
            rect = pygame.Rect(0, 0, disk_width(flying), DISK_H)
            rect.center = (round(pos.x), round(pos.y))
            pygame.draw.rect(screen, COLORS[flying], rect, border_radius=12)

        text = font.render(
            f"Moves: {moves}   Minimum: {2 ** NUM_DISKS - 1}   R = restart   D = solve",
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