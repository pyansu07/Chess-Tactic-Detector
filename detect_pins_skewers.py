import chess
import chess.pgn
import chess.engine
import json
import os
import sys

# --- CONFIGURATION ---
STOCKFISH_PATH = r"C:\Users\pyans\Documents\ChessTacticDetector\stockfish-windows-x86-64-avx2\stockfish\stockfish-windows-x86-64-avx2.exe"
PGN_FILE = "games.pgn.txt"
ANALYSIS_TIME = 0.1  # seconds for engine to think


def get_tactic_details(board, move):
    """Extract piece and target info before move is pushed."""
    moving_piece = board.piece_at(move.from_square)
    target_piece = board.piece_at(move.to_square)
    return {
        "piece": chess.piece_name(moving_piece.piece_type).lower() if moving_piece else "unknown",
        "target": chess.piece_name(target_piece.piece_type).lower() if target_piece else "empty_square"
    }


def detects_skewer(board):
    """
    Detects skewers: a high-value piece in front of a lower-value piece along a ray from an enemy sliding piece.
    """
    piece_values = {
        chess.KING: 1000,  # effectively infinite
        chess.QUEEN: 9,
        chess.ROOK: 5,
        chess.BISHOP: 3,
        chess.KNIGHT: 3,
        chess.PAWN: 1
    }

    # For each sliding piece (bishop, rook, queen)
    for square in chess.SQUARES:
        attacker = board.piece_at(square)
        if attacker and attacker.piece_type in (chess.BISHOP, chess.ROOK, chess.QUEEN):
            # Scan all ray directions for that piece
            for target_sq in board.attacks(square):
                target_piece = board.piece_at(target_sq)
                if target_piece:
                    # Check next square in same direction
                    dir_file = chess.square_file(target_sq) - chess.square_file(square)
                    dir_rank = chess.square_rank(target_sq) - chess.square_rank(square)
                    next_file = chess.square_file(target_sq) + dir_file
                    next_rank = chess.square_rank(target_sq) + dir_rank

                    if 0 <= next_file <= 7 and 0 <= next_rank <= 7:
                        next_sq = chess.square(next_file, next_rank)
                        behind_piece = board.piece_at(next_sq)

                        if behind_piece and target_piece.color != attacker.color and behind_piece.color != attacker.color:
                            if piece_values[target_piece.piece_type] > piece_values[behind_piece.piece_type]:
                                return True
    return False


def is_move_a_tactic(board, move):
    """
    Returns True if the move creates a pin or skewer.
    """
    board.push(move)

    # Pin detection
    for color in [chess.WHITE, chess.BLACK]:
        for square in chess.SQUARES:
            piece = board.piece_at(square)
            if piece and board.is_pinned(color, square):
                board.pop()
                return True

    # Skewer detection
    if detects_skewer(board):
        board.pop()
        return True

    board.pop()
    return False


def analyze_all_games():
    # --- Check Stockfish exists before running ---
    if not os.path.isfile(STOCKFISH_PATH):
        print(f"ERROR: Stockfish executable not found at '{STOCKFISH_PATH}'.")
        sys.exit(1)

    try:
        engine = chess.engine.SimpleEngine.popen_uci(STOCKFISH_PATH)
    except PermissionError:
        print(f"ERROR: Permission denied when trying to run '{STOCKFISH_PATH}'.")
        sys.exit(1)

    final_results = {}

    with open(PGN_FILE) as pgn:
        game_id = 1
        while True:
            game = chess.pgn.read_game(pgn)
            if game is None:
                break

            game_key = f"game_{game_id}"
            final_results[game_key] = {"executed": [], "missed": [], "allowed": []}
            board = game.board()

            print(f"Analyzing {game_key}...")

            for move_number, move in enumerate(game.mainline_moves(), 1):
                player_color = board.turn

                # Engine's best move BEFORE actual move
                info = engine.analyse(board, chess.engine.Limit(time=ANALYSIS_TIME))
                best_move = info.get("pv")[0] if "pv" in info else None

                # Capture details before push
                details = get_tactic_details(board, move)

                # 1. EXECUTED
                if is_move_a_tactic(board, move):
                    final_results[game_key]["executed"].append({
                        "move_number": move_number // 2 + 1,
                        "tactic": "pin/skewer",
                        "piece": details["piece"],
                        "target": details["target"]
                    })

                # 2. MISSED
                if best_move and is_move_a_tactic(board, best_move) and not is_move_a_tactic(board, move):
                    missed_details = get_tactic_details(board, best_move)
                    final_results[game_key]["missed"].append({
                        "move_number": move_number // 2 + 1,
                        "tactic": "pin/skewer",
                        "piece": missed_details["piece"],
                        "target": missed_details["target"]
                    })

                # 3. ALLOWED
                board.push(move)
                if not board.is_game_over():
                    info_after = engine.analyse(board, chess.engine.Limit(time=ANALYSIS_TIME))
                    opponent_best_move = info_after.get("pv")[0] if "pv" in info_after else None
                    if opponent_best_move and is_move_a_tactic(board, opponent_best_move):
                        allowed_details = get_tactic_details(board, opponent_best_move)
                        final_results[game_key]["allowed"].append({
                            "move_number": move_number // 2 + 1,
                            "tactic": "pin/skewer",
                            "piece": allowed_details["piece"],
                            "target": allowed_details["target"]
                        })

            game_id += 1

    engine.quit()

    print("\n--- ANALYSIS COMPLETE ---")
    print(json.dumps(final_results, indent=2))

    with open("results.json", "w") as f:
        json.dump(final_results, f, indent=2)
    print("\nResults saved to results.json")


if __name__ == "__main__":
    analyze_all_games()
