# Chess Tactics Detector

This project is an implementation of the **"Detecting Pins and Skewers in Chess Games"** assignment.
It analyzes chess PGN files to identify **executed**, **missed**, and **allowed** tactical opportunities involving **pins** and **skewers**.

---

## Logic Explanation

The program iterates through each move of every game in the provided `games.pgn` file and classifies tactics using **Stockfish** analysis and **python-chess** position evaluation.

### Step-by-step Process

1. **Engine Analysis Before the Move**

   * For the current board position, Stockfish is run with a short think time (`ANALYSIS_TIME` seconds) to find the engine’s best move (`best_move`).
   * This provides the theoretical strongest move in the position.

2. **Executed Tactic Detection**

   * The script records the moving piece and its target square before making the move.
   * It then temporarily applies the move and checks:

     * **Pin**: Uses `board.is_pinned()` from `python-chess` to detect if the move results in a pinned piece (either absolute or relative pin).
     * **Skewer**: Uses a custom detection function that:

       1. Iterates over all sliding pieces (bishop, rook, queen).
       2. For each sliding piece, scans along its attack rays.
       3. If it finds a higher-value piece (king, queen, rook) attacked with a lower-value piece behind it along the same line, it marks it as a **skewer**.
   * If the move creates a pin or skewer, it is classified as **executed**.

3. **Missed Tactic Detection**

   * The program compares the move actually played with Stockfish’s `best_move`.
   * If:

     * `best_move` is a tactic (creates a pin or skewer), **and**
     * The played move is **not** a tactic,
       then the opportunity is classified as **missed**.

4. **Allowed Tactic Detection**

   * The player’s move is permanently applied to the board.
   * Stockfish is asked for the opponent’s best reply in the new position.
   * If that reply is a tactic, the player’s last move allowed their opponent to create a pin or skewer, and it is classified as **allowed**.

5. **Result Storage**

   * All findings are stored in a JSON-friendly dictionary structure:

     ```json
     {
       "game_1": {
         "executed": [
           {"move_number": 12, "tactic": "pin", "piece": "bishop", "target": "queen"}
         ],
         "missed": [],
         "allowed": []
       }
     }
     ```
   * The final results are saved to `results.json` and also printed to the console.

---

## How to Run the Program

### 1. Prerequisites

* **Python 3.x**
* **Stockfish chess engine** (download from [stockfishchess.org](https://stockfishchess.org/download/))

### 2. Setup

```bash
# Clone or download the project
# Create and activate a virtual environment
python -m venv venv
source venv/bin/activate  # On macOS/Linux
venv\Scripts\activate     # On Windows

# Install dependencies
pip install -r requirements.txt
```

### 3. Configuration

* Place the Stockfish executable in a known location.
* Open `detect_pins_skewers.py` and set:

```python
STOCKFISH_PATH = r"full\\path\\to\\stockfish.exe"
```

### 4. Execution

```bash
python detect_pins_skewers.py
```

* The results will be shown in the terminal and saved in `results.json`.

---

## Output Example

```plaintext
Analyzing game_1...
Analyzing game_2...
--- ANALYSIS COMPLETE ---
{
  "game_1": {
    "executed": [
      {"move_number": 12, "tactic": "pin", "piece": "bishop", "target": "queen"}
    ],
    "missed": [],
    "allowed": []
  }
}
Results saved to results.json
```

---