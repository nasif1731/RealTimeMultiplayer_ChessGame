import socket
import threading
import json
import chess
import time

class ChessGame:
    def __init__(self, white_player, black_player):
        self.board = chess.Board()
        self.white_player = white_player
        self.black_player = black_player
        self.current_player = white_player
        self.spectators = []
        self.chat_messages = []
        self.game_over = False
        # self.time_limit = 60  # 10 minutes per player
        # self.white_time = self.time_limit
        # self.black_time = self.time_limit
        # self.last_move_time = time.time()

    def make_move(self, move_uci):
        try:
            move = chess.Move.from_uci(move_uci)
            if move in self.board.legal_moves:
                self.board.push(move)
                self.current_player = self.black_player if self.current_player == self.white_player else self.white_player
                self.last_move_time = time.time()
                return True
            return False
        except:
            return False

    def get_game_state(self):
        return {
            'fen': self.board.fen(),
            'current_player': 'white' if self.current_player == self.white_player else 'black',
            'is_check': self.board.is_check(),
            'is_checkmate': self.board.is_checkmate(),
            'is_stalemate': self.board.is_stalemate(),
            'white_time': self.white_time,
            'black_time': self.black_time
        }

    # def update_time_and_check_timeout(self):
    #     now = time.time()
    #     elapsed = now - self.last_move_time
    #     if self.current_player == self.white_player:
    #         self.white_time -= elapsed
    #     else:
    #         self.black_time -= elapsed
    #     self.last_move_time = now

    #     if (self.white_time <= 0 and self.current_player == self.white_player) or \
    #        (self.black_time <= 0 and self.current_player == self.black_player):
    #         print("⏰ Time expired! Switching turn...")
    #         self.current_player = self.black_player if self.current_player == self.white_player else self.white_player
    #         self.last_move_time = time.time()
    #         return True
    #     return False

class ChessServer:
    def __init__(self, host='0.0.0.0', port=5555):
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.bind((host, port))
        self.server.listen(10)
        self.games = {}
        self.waiting_players = []
        self.clients = {}
        self.max_games = 2
        print(f"Server started on {host}:{port}")

    def get_active_game_count(self):
        return len(set(id(g) for g in self.games.values()))

    def start(self):
        while True:
            client_socket, address = self.server.accept()
            print(f"New connection from {address}")
            threading.Thread(target=self.handle_client, args=(client_socket,)).start()

    def handle_client(self, client_socket):
        try:
            client_info = json.loads(client_socket.recv(1024).decode())
            client_id = client_info['client_id']

            if client_info['type'] == 'player':
                if self.get_active_game_count() >= self.max_games and not self.waiting_players:
                    client_socket.send(json.dumps({'type': 'error', 'message': 'Server full'}).encode())
                    client_socket.close()
                    return

            self.clients[client_id] = client_socket
            print(f"Connected: {client_id} ({client_info['type']})")

            if client_info['type'] == 'player':
                self.handle_player(client_id, client_socket)
            elif client_info['type'] == 'spectator':
                self.handle_spectator(client_id, client_socket, client_info['game_id'])

        except Exception as e:
            print(f"Error in handle_client: {e}")
            if 'client_id' in locals():
                self.remove_client(client_id)

    def handle_player(self, client_id, client_socket):
        if self.waiting_players:
            opponent_id = self.waiting_players.pop(0)
            game = ChessGame(opponent_id, client_id)
            self.games[client_id] = game
            self.games[opponent_id] = game

            self.send_message(opponent_id, {'type': 'game_start', 'color': 'white'})
            self.send_message(client_id, {'type': 'game_start', 'color': 'black'})
            self.broadcast_game_state(game, game.get_game_state())

            # def timeout_checker():
            #     while not game.game_over:
            #         time.sleep(1)
            #         if game.update_time_and_check_timeout():
            #             self.broadcast_game_state(game, game.get_game_state())
            #             self.send_message(game.white_player, {'type': 'timeout', 'message': 'Turn switched due to timeout'})
            #             self.send_message(game.black_player, {'type': 'timeout', 'message': 'Turn switched due to timeout'})

            # threading.Thread(target=timeout_checker, daemon=True).start()

        else:
            self.waiting_players.append(client_id)
            self.send_message(client_id, {'type': 'waiting'})

        while True:
            try:
                data = client_socket.recv(1024).decode()
                if not data:
                    break
                message = json.loads(data)

                if message['type'] == 'move':
                    game = self.games.get(client_id)
                    if game and game.current_player == client_id and game.make_move(message['move']):
                        self.broadcast_game_state(game, game.get_game_state())

                elif message['type'] == 'chat':
                    game = self.games.get(client_id)
                    if game:
                        sender_color = "White" if client_id == game.white_player else "Black"
                        self.broadcast_chat(game, sender_color, message['message'])

            except Exception as e:
                print(f"Error handling message: {e}")
                break

        self.remove_client(client_id)

    def handle_spectator(self, client_id, client_socket, game_id):
        try:
            game = self.games.get(game_id)
            if game:
                game.spectators.append(client_id)
                self.send_message(client_id, {'type': 'game_state', 'state': game.get_game_state()})
                while True:
                    if not client_socket.recv(1024):
                        break
            else:
                self.send_message(client_id, {'type': 'error', 'message': 'Game not found'})
        except:
            pass
        finally:
            self.remove_client(client_id)

    def broadcast_game_state(self, game, state):
        recipients = [game.white_player, game.black_player] + game.spectators
        for r in recipients:
            self.send_message(r, {'type': 'game_state', 'state': state})

    def broadcast_chat(self, game, sender_color, message):
        recipients = [game.white_player, game.black_player] + game.spectators
        chat_message = {'type': 'chat', 'sender': sender_color, 'message': message}
        game.chat_messages.append(chat_message)
        for r in recipients:
            self.send_message(r, chat_message)

    def send_message(self, client_id, message):
        try:
            sock = self.clients.get(client_id)
            if sock:
                sock.send(json.dumps(message).encode())
        except Exception as e:
            print(f"Error sending to {client_id}: {e}")
            self.remove_client(client_id)

    def remove_client(self, client_id):
        if client_id in self.waiting_players:
            self.waiting_players.remove(client_id)
        sock = self.clients.pop(client_id, None)
        if sock:
            try:
                sock.close()
            except:
                pass

        game = self.games.get(client_id)
        if game:
            if client_id in game.spectators:
                game.spectators.remove(client_id)
            else:
                opponent = game.black_player if client_id == game.white_player else game.white_player
                self.send_message(opponent, {'type': 'opponent_disconnected'})
                self.games.pop(opponent, None)
            self.games.pop(client_id, None)

if __name__ == "__main__":
    server = ChessServer()
    server.start()
