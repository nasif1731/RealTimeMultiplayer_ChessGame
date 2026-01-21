import socket
import json
import threading
import pygame
import chess
import uuid
import time
import sys

# Initialize Pygame
pygame.init()

# Constants
WINDOW_SIZE = 1000
HEADER_HEIGHT = 50
BOARD_SIZE = 600
SQUARE_SIZE = BOARD_SIZE // 8
PIECE_SIZE = SQUARE_SIZE - 10
CHAT_WIDTH = 300
CHAT_HEIGHT = BOARD_SIZE + HEADER_HEIGHT
CHAT_INPUT_HEIGHT = 40
MAX_CHAT_MESSAGES = 15
TIME_LIMIT = 60  # seconds per player

# Colors
WHITE = (0, 0, 0)
BLACK = (255, 255, 255)
GRAY = (128, 128, 128)
DARK_SQUARE = (118, 150, 86)
LIGHT_SQUARE = (238, 238, 210)
HIGHLIGHT = (186, 202, 43)
VALID_MOVE_HIGHLIGHT = (102, 204, 255, 120)
CHAT_BG = (240, 240, 240)
INPUT_BG = (255, 255, 255)

class ChessClient:
    def __init__(self, host='127.0.0.1', port=5555):
        self.setup_network(host, port)
        self.setup_game_state()
        self.setup_pygame_ui()

    def setup_network(self, host, port):
        self.client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.host = host
        self.port = port
        self.client_id = str(uuid.uuid4())
        self.running = True

    def setup_game_state(self):
        self.board = chess.Board()
        self.color = None
        self.is_my_turn = False
        self.selected_square = None
        self.valid_moves = []
        self.chat_messages = []
        self.chat_input = ""
        self.game_started = False
        self.white_time = TIME_LIMIT
        self.black_time = TIME_LIMIT
        self.last_tick = time.time()
        self.pieces = {
                "P": "♙", "R": "♖", "N": "♘", "B": "♗", "Q": "♕", "K": "♔",
                "p": "♟", "r": "♜", "n": "♞", "b": "♝", "q": "♛", "k": "♚"
        }

    def setup_pygame_ui(self):
        self.screen = pygame.display.set_mode((WINDOW_SIZE, BOARD_SIZE + HEADER_HEIGHT))
        pygame.display.set_caption("Multiplayer Chess")
        self.piece_font = pygame.font.SysFont('Arial', PIECE_SIZE)
        self.chat_font = pygame.font.SysFont('Arial', 16)
        self.status_font = pygame.font.SysFont('Arial', 20)
        self.timer_font = pygame.font.SysFont('Arial', 18)
        print(f"\n=== Your Game ID: {self.client_id} ===\n")

    def connect(self):
        try:
            self.client.connect((self.host, self.port))
            self.send_message({'type': 'player', 'client_id': self.client_id})
            self.handle_message(json.loads(self.client.recv(1024).decode()))
            threading.Thread(target=self.receive_messages, daemon=True).start()
            return True
        except Exception as e:
            print(f"Connection error: {e}")
            self.shutdown()
            return False

    def send_message(self, message):
        try:
            self.client.send(json.dumps(message).encode())
        except:
            self.shutdown()

    def receive_messages(self):
        while self.running:
            try:
                data = self.client.recv(1024).decode()
                if not data:
                    break
                self.handle_message(json.loads(data))
            except:
                break
        self.shutdown()

    def handle_message(self, msg):
        if msg['type'] == 'game_start':
            self.color = msg['color']
            self.is_my_turn = (self.color == 'white')
            self.game_started = True
            self.system_message(f"Game started! You are playing as {self.color}")
        elif msg['type'] == 'game_state':
            self.board = chess.Board(msg['state']['fen'])
            self.is_my_turn = (msg['state']['current_player'] == self.color)
        elif msg['type'] == 'chat':
            self.add_chat_message(f"{msg['sender']}: {msg['message']}")
        elif msg['type'] == 'opponent_disconnected':
            self.system_message("Opponent disconnected")

    def system_message(self, message):
        print("System:", message)
        self.add_chat_message("System: " + message)

    def add_chat_message(self, message):
        self.chat_messages.append(message)
        if len(self.chat_messages) > MAX_CHAT_MESSAGES:
            self.chat_messages.pop(0)

    def get_square_from_pos(self, pos):
        x, y = pos
        if x >= WINDOW_SIZE - CHAT_WIDTH or y < HEADER_HEIGHT:
            return None
        file = (x - (WINDOW_SIZE - CHAT_WIDTH - BOARD_SIZE) // 2) // SQUARE_SIZE
        rank = 7 - ((y - HEADER_HEIGHT) // SQUARE_SIZE)
        return chess.square(file, rank) if 0 <= file <= 7 and 0 <= rank <= 7 else None

    def draw_header(self):
        header_rect = pygame.Rect(0, 0, WINDOW_SIZE - CHAT_WIDTH, HEADER_HEIGHT)
        pygame.draw.rect(self.screen, (220, 220, 220), header_rect)

        offset_x = (WINDOW_SIZE - CHAT_WIDTH - BOARD_SIZE) // 2
        status_text = "Your turn" if self.is_my_turn else "Opponent's turn"
        if not self.game_started:
            status_text = "Waiting for the Opponent..."
        status = self.status_font.render(status_text, True, WHITE)
        self.screen.blit(status, (offset_x + 10, 10))

    def draw_chat(self):
        chat_rect = pygame.Rect(WINDOW_SIZE - CHAT_WIDTH, 0, CHAT_WIDTH, CHAT_HEIGHT)
        pygame.draw.rect(self.screen, CHAT_BG, chat_rect)
        y = CHAT_HEIGHT - CHAT_INPUT_HEIGHT - 20
        for msg in reversed(self.chat_messages):
            text = self.chat_font.render(msg, True, (0, 0, 0))
            self.screen.blit(text, text.get_rect(left=WINDOW_SIZE - CHAT_WIDTH + 5, bottom=y))
            y -= 20
            if y < 0:
                break
        input_rect = pygame.Rect(WINDOW_SIZE - CHAT_WIDTH, CHAT_HEIGHT - CHAT_INPUT_HEIGHT, CHAT_WIDTH, CHAT_INPUT_HEIGHT)
        pygame.draw.rect(self.screen, INPUT_BG, input_rect)
        pygame.draw.rect(self.screen, BLACK, input_rect, 1)
        if self.chat_input:
            text = self.chat_font.render(self.chat_input, True, BLACK)
            self.screen.blit(text, (input_rect.left + 5, input_rect.top + 10))

    def draw_board(self):
        now = time.time()
        elapsed = now - self.last_tick
        self.last_tick = now
        if self.is_my_turn:
            if self.color == 'white':
                self.white_time -= elapsed
            else:
                self.black_time -= elapsed

        offset_x = (WINDOW_SIZE - CHAT_WIDTH - BOARD_SIZE) // 2
        for rank in range(8):
            for file in range(8):
                color = LIGHT_SQUARE if (rank + file) % 2 == 0 else DARK_SQUARE
                rect = pygame.Rect(offset_x + file * SQUARE_SIZE, HEADER_HEIGHT + (7 - rank) * SQUARE_SIZE, SQUARE_SIZE, SQUARE_SIZE)
                pygame.draw.rect(self.screen, color, rect)

        if self.selected_square:
            file = chess.square_file(self.selected_square)
            rank = chess.square_rank(self.selected_square)
            pygame.draw.rect(self.screen, HIGHLIGHT,
                             (offset_x + file * SQUARE_SIZE, HEADER_HEIGHT + (7 - rank) * SQUARE_SIZE, SQUARE_SIZE, SQUARE_SIZE))

        highlight_surface = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
        highlight_surface.fill(VALID_MOVE_HIGHLIGHT)
        for square in self.valid_moves:
            file = chess.square_file(square)
            rank = chess.square_rank(square)
            self.screen.blit(highlight_surface, (offset_x + file * SQUARE_SIZE, HEADER_HEIGHT + (7 - rank) * SQUARE_SIZE))

        for square in chess.SQUARES:
            piece = self.board.piece_at(square)
            if piece:
                file = chess.square_file(square)
                rank = chess.square_rank(square)
                text = self.piece_font.render(self.pieces[piece.symbol()], True, BLACK if piece.color else WHITE)
                center = (offset_x + file * SQUARE_SIZE + SQUARE_SIZE // 2, HEADER_HEIGHT + (7 - rank) * SQUARE_SIZE + SQUARE_SIZE // 2)
                self.screen.blit(text, text.get_rect(center=center))

        self.draw_chat()

    def handle_click(self, pos):
        if not (self.game_started and self.is_my_turn):
            return
        square = self.get_square_from_pos(pos)
        if square is None:
            return
        if self.selected_square is None:
            piece = self.board.piece_at(square)
            if piece and ((piece.color and self.color == 'white') or (not piece.color and self.color == 'black')):
                self.selected_square = square
                self.valid_moves = [m.to_square for m in self.board.legal_moves if m.from_square == square]
        else:
            move = chess.Move(self.selected_square, square)
            if move in self.board.legal_moves:
                self.send_message({'type': 'move', 'move': move.uci()})
            self.selected_square = None
            self.valid_moves = []

    def handle_key(self, key):
        if key == pygame.K_RETURN and self.chat_input.strip():
            self.send_message({'type': 'chat', 'message': self.chat_input.strip()})
            self.chat_input = ""
        elif key == pygame.K_BACKSPACE:
            self.chat_input = self.chat_input[:-1]
        elif len(self.chat_input) < 50:
            self.chat_input += pygame.key.name(key)

    def run(self):
        self.last_tick = time.time()
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.shutdown()
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    self.handle_click(event.pos)
                elif event.type == pygame.KEYDOWN:
                    self.handle_key(event.key)

            self.screen.fill(GRAY)
            self.draw_header()
            self.draw_board()
            pygame.display.flip()

    def shutdown(self):
        self.running = False
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    client = ChessClient()
    if client.connect():
        client.run()
