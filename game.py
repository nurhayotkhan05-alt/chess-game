"""
3D shaxmat
O'rnatish:       pip install -U ursina chess
Ishga tushirish: python shaxmat_3d.py
"""
import math
import random
import chess
from ursina import *

app = Ursina(title="3D shaxmat", borderless=False)


def rgb(r, g, b):
    return color.Color(r / 255, g / 255, b / 255, 1)


window.color = rgb(31, 74, 61)

WHITE, BLACK = (255, 244, 220), (70, 60, 56)


# ---------- SHAKLLAR ----------
# aylanma shakl nuqtalari: (radius, balandlik)
BASE = [(0, 0), (.36, 0), (.36, .1), (.26, .18)]
SHAPES = {
    chess.PAWN:   [(.14, .5), (.24, .55), (.12, .6), (.2, .72), (.17, .86), (0, .92)],
    chess.ROOK:   [(.2, .65), (.3, .72), (.3, .98), (0, .98)],
    chess.KNIGHT: [(.24, .3), (0, .32)],
    chess.BISHOP: [(.12, .7), (.22, .76), (.2, .98), (.06, 1.14), (.09, 1.2), (0, 1.25)],
    chess.QUEEN:  [(.13, .9), (.24, .96), (.17, 1.02), (.29, 1.28), (.1, 1.3), (.1, 1.42), (0, 1.45)],
    chess.KING:   [(.15, .95), (.26, 1.02), (.18, 1.08), (.26, 1.32), (0, 1.38)],
}


def lathe(points, base, sides=20):
    """Profilni aylantirib shakl yasaydi, soyani rangga qo'shadi."""
    verts, cols = [], []
    for (r1, y1), (r2, y2) in zip(points, points[1:]):
        for i in range(sides):
            a, b = math.tau * i / sides, math.tau * (i + 1) / sides
            quad = [(r1, y1, a), (r1, y1, b), (r2, y2, b), (r2, y2, a)]
            light = 0.75 + 0.25 * math.cos((a + b) / 2 + 2.2)
            if y2 - y1 < 0.03:
                light = 1.0
            shade = color.Color(*(c / 255 * light for c in base), 1)
            for k in (0, 1, 2, 0, 2, 3):
                r, y, angle = quad[k]
                verts.append((r * math.cos(angle), y, r * math.sin(angle)))
                cols.append(shade)
    return Mesh(vertices=verts, colors=cols)


def block(parent, base, pos, size):
    """Qutiga o'xshash qism (ot boshi, xoch, qal'a tishlari)."""
    e = Entity(parent=parent, position=pos, scale=size)
    corners = lambda y: [(-.5, y, -.5), (.5, y, -.5), (.5, y, .5), (-.5, y, .5)]
    low, high = corners(-.5), corners(.5)
    faces = [(high, 1.0), (low, .5)]
    for i, light in zip(range(4), (.9, .7, .6, .8)):
        j = (i + 1) % 4
        faces.append(([low[i], low[j], high[j], high[i]], light))
    for quad, light in faces:
        shade = color.Color(*(c / 255 * light for c in base), 1)
        Entity(parent=e, double_sided=True,
               model=Mesh(vertices=[quad[k] for k in (0, 1, 2, 0, 2, 3)],
                          colors=[shade] * 6))
    return e


def make_piece(piece, square):
    base = WHITE if piece.color == chess.WHITE else BLACK
    root = Entity(position=square_pos(square))
    Entity(parent=root, model=lathe(BASE + SHAPES[piece.piece_type], base),
           double_sided=True)
    if piece.piece_type == chess.KNIGHT:
        block(root, base, (0, .55, 0), (.26, .55, .3))
        block(root, base, (0, .86, .14), (.24, .26, .55))
        for x in (-.08, .08):
            block(root, base, (x, 1.07, -.07), (.07, .18, .08))
    elif piece.piece_type == chess.ROOK:
        for x, z in ((.21, 0), (-.21, 0), (0, .21), (0, -.21)):
            block(root, base, (x, 1.04, z), (.16, .14, .16))
    elif piece.piece_type == chess.KING:
        block(root, base, (0, 1.52, 0), (.08, .34, .08))
        block(root, base, (0, 1.56, 0), (.24, .08, .08))
    if piece.color == chess.BLACK:
        root.rotation_y = 180
    root.collider = BoxCollider(root, center=Vec3(0, .6, 0), size=Vec3(.7, 1.2, .7))
    root.square = square
    return root


def square_pos(square):
    return Vec3(chess.square_file(square) - 3.5, .05, chess.square_rank(square) - 3.5)


# ---------- TAXTA ----------
Entity(model="cube", color=rgb(74, 44, 23), scale=(9, .4, 9), y=-.25)
squares = {}
for sq in chess.SQUARES:
    p = square_pos(sq)
    e = Entity(model="cube", scale=(1, .1, 1), position=(p.x, 0, p.z), collider="box")
    e.square = sq
    squares[sq] = e

board = chess.Board()
pieces = []
selected = None
vs_bot = False
bot_wait = 0

status = Text(origin=(0, 0), y=.45, scale=1.4)
Text("Bosish: yurish | Sichqonchani bosib sudrash yoki strelkalar: aylantirish\n"
     "G'ildirak: yaqinlashtirish | U: orqaga",
     origin=(0, 0), y=-.46, scale=.8)

pivot = Entity(rotation_x=35, rotation_y=-20)
press = None
camera.parent = pivot
camera.position = (0, 0, -18)
camera.rotation = (0, 0, 0)
camera.fov = 40


def refresh():
    for e in pieces:
        destroy(e)
    pieces.clear()
    for sq, piece in board.piece_map().items():
        pieces.append(make_piece(piece, sq))

    targets = {m.to_square for m in board.legal_moves if m.from_square == selected}
    last = board.peek() if board.move_stack else None
    for sq, e in squares.items():
        light = (chess.square_file(sq) + chess.square_rank(sq)) % 2
        c = rgb(232, 204, 152) if light else rgb(138, 90, 52)
        if last and sq in (last.from_square, last.to_square):
            c = rgb(201, 180, 74)
        if sq in targets:
            c = rgb(95, 174, 110)
        if sq == selected:
            c = rgb(74, 144, 217)
        if board.is_check() and sq == board.king(board.turn):
            c = rgb(208, 72, 58)
        e.color = c

    side = "Oqlar" if board.turn else "Qoralar"
    if board.is_checkmate():
        text = "Mot! " + ("Qoralar" if board.turn else "Oqlar") + " yutdi"
    elif board.is_game_over():
        text = "Durang"
    else:
        text = ("Shoh! " if board.is_check() else "") + side + " yuradi"
    mode = "Kompyuterga qarshi" if vs_bot else "Ikki kishi"
    status.text = f"{text}  ({mode})"


# ---------- KOMPYUTER ----------
VALUE = {chess.PAWN: 100, chess.KNIGHT: 320, chess.BISHOP: 330,
         chess.ROOK: 500, chess.QUEEN: 900, chess.KING: 0}


def evaluate():
    total = 0
    for sq, p in board.piece_map().items():
        center = 0
        if p.piece_type != chess.KING:
            center = 14 - 2 * (abs(chess.square_file(sq) - 3.5) + abs(chess.square_rank(sq) - 3.5))
        total += (VALUE[p.piece_type] + center) * (1 if p.color == board.turn else -1)
    return total


def ordered():
    return sorted(board.legal_moves, key=board.is_capture, reverse=True)


def search(depth, alpha, beta):
    if board.is_checkmate():
        return -100000 - depth
    if board.is_stalemate() or board.is_insufficient_material():
        return 0
    if depth == 0:
        return evaluate()
    for move in ordered():
        board.push(move)
        value = -search(depth - 1, -beta, -alpha)
        board.pop()
        if value >= beta:
            return beta
        alpha = max(alpha, value)
    return alpha


def bot_move():
    best, best_value = None, -10 ** 9
    for move in ordered():
        board.push(move)
        value = -search(2, -10 ** 9, 10 ** 9) + random.random() * 8
        board.pop()
        if value > best_value:
            best, best_value = move, value
    if best:
        board.push(best)
    refresh()


# ---------- BOSHQARUV ----------
def click(sq):
    global selected, bot_wait
    if bot_wait or board.is_game_over():
        return
    for move in board.legal_moves:
        if (move.from_square == selected and move.to_square == sq
                and move.promotion in (None, chess.QUEEN)):
            board.push(move)
            selected = None
            refresh()
            if vs_bot and not board.is_game_over():
                status.text = "Kompyuter o'ylayapti..."
                bot_wait = .3
            return
    piece = board.piece_at(sq)
    selected = sq if piece and piece.color == board.turn else None
    refresh()


def new_game(bot):
    global selected, vs_bot, bot_wait
    vs_bot = bot
    selected, bot_wait = None, 0
    board.reset()
    refresh()


def undo():
    global selected, bot_wait
    if not board.move_stack:
        return
    board.pop()
    if vs_bot and board.turn == chess.BLACK and board.move_stack:
        board.pop()
    selected, bot_wait = None, 0
    refresh()


def input(key):
    global press
    if key == "left mouse down":
        press = Vec2(mouse.x, mouse.y)
    elif key == "left mouse up" and press is not None:
        # sudralmagan bo'lsa, bu oddiy bosish
        if distance_2d(press, Vec2(mouse.x, mouse.y)) < .015:
            sq = getattr(mouse.hovered_entity, "square", None)
            if sq is not None:
                click(sq)
        press = None
    elif key == "scroll up":
        camera.z = min(-11, camera.z + 1)
    elif key == "scroll down":
        camera.z = max(-28, camera.z - 1)
    elif key == "u":
        undo()


def update():
    global bot_wait
    if held_keys["left mouse"] or held_keys["right mouse"]:
        pivot.rotation_y += mouse.velocity[0] * 150
        pivot.rotation_x -= mouse.velocity[1] * 100
    pivot.rotation_y += (held_keys["left arrow"] - held_keys["right arrow"]) * 90 * time.dt
    pivot.rotation_x += (held_keys["up arrow"] - held_keys["down arrow"]) * 60 * time.dt
    pivot.rotation_x = clamp(pivot.rotation_x, 15, 89)
    if bot_wait:
        bot_wait -= time.dt
        if bot_wait <= 0:
            bot_wait = 0
            bot_move()


# ekrandagi tugmalar
for text, x, action in (("Kompyuter bilan", -.33, Func(new_game, True)),
                        ("Ikki kishi", 0, Func(new_game, False)),
                        ("Orqaga", .33, Func(undo))):
    button = Button(text=text, position=(x, .38), scale=(.3, .055),
                    color=rgb(43, 28, 18))
    button.on_click = action


refresh()
app.run()