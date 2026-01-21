# 🎮 PyNet-Arena: Real-Time Multiplayer Engine

**Play. Spectate. Sync.**  
*A robust Python-based multiplayer game architecture featuring a dedicated time server, spectator mode, and real-time state synchronization.*

---

## 🧐 What is this?

This isn't just a game; it's a **Distributed System**.

Most multiplayer tutorials stop at "send message, receive message." **PyNet-Arena** goes further. It implements a fully synchronized game loop where:

1. **Time Server** ensures all machines agree on the global clock.
2. **Game Server** manages the authoritative state.
3. **Clients** render the game and send inputs.
4. **Spectators** can watch the chaos unfold in real-time without interfering.

Whether you are building a simple arcade shooter or a complex strategy game, this architecture handles the heavy lifting of networking.

---

## ⚙️ System Architecture

The system is split into specialized components to ensure low latency and fairness.

| Component | File | Role |
| --- | --- | --- |
| **The Authority** | `server.py` | The central brain. Maintains game state, handles physics/logic, and broadcasts updates to everyone. |
| **The Player** | `client.py` | The interface. Captures user input (keyboard/mouse) and renders the game world based on server updates. |
| **The Watcher** | `spectator.py` | A passive client. Connects to the server to receive state updates for visualization but sends no input. |
| **The Clock** | `time_server.py` | The heartbeat. Provides a unified timestamp to prevent "lag" or "desync" issues between clients. |
| **The Core** | `main.py` | The entry point / shared logic library used to bootstrap the application. |

---

## 🚀 Quick Start

To run the full system, you will need to open **multiple terminal windows**.

### 1. Start the Time Server

First, establish the global clock so everyone is in sync.

```bash
python time_server.py
```

### 2. Start the Game Server

Launch the game instance. This will listen for incoming players.

```bash
python server.py
```

### 3. Join as a Player (Client)

Open a new terminal to join the game. You can run this multiple times for multiple players!

```bash
python client.py
```

### 4. Join as a Spectator (Optional)

Want to watch without playing?

```bash
python spectator.py
```

---

## 🕹️ Features

* **⏱️ Precision Synchronization:** Uses `time_server.py` to calculate offsets, ensuring that Player A sees the same thing as Player B at the exact same time.
* **👀 Live Spectator Mode:** Decoupled rendering logic allows `spectator.py` to view the game state purely as a stream.
* **🛡️ Authoritative Server:** `server.py` validates all moves, preventing cheating (like speed hacks) from the client side.
* **🔌 Raw Socket Power:** Built on Python's native `socket` library for maximum control over the TCP/UDP packets.

---

## 🔧 How it Works (Under the Hood)

1. **Handshake:** When `client.py` starts, it first pings `time_server.py` to calculate network latency and clock drift.
2. **Connection:** The client connects to `server.py` and registers a player entity.
3. **Game Loop:**
   * **Input:** Client sends keystrokes to Server.
   * **Process:** Server updates positions based on inputs.
   * **Broadcast:** Server sends the new `Game State` (JSON/Pickle) to all Clients and Spectators.
   * **Render:** `main.py` logic draws the new state on the screen.

---

## 📜 Requirements

* Python 3.x
* (Optional) `pygame` if the rendering engine uses it (check imports in `main.py`).

```bash
pip install pygame
```

---

**Ready to Play?**  
*Clone the repo and start your servers!*
