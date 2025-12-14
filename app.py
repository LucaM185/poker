from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import json
from datetime import datetime

app = Flask(__name__)
CORS(app)

# In-memory storage
users = {}
bets = []
current_bet = 0  # Current highest bet amount
turn_order = []  # List of player names in turn order
current_turn_index = 0  # Index of current player's turn

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    name = data.get('name', '').strip()
    
    if not name:
        return jsonify({'error': 'Name is required'}), 400
    
    if name not in users:
        users[name] = {
            'name': name,
            'balance': 500,
            'joined_at': datetime.now().isoformat()
        }
        # Add to turn order if not already there
        if name not in turn_order:
            turn_order.append(name)
    
    return jsonify(users[name])

@app.route('/api/users', methods=['GET'])
def get_users():
    return jsonify(list(users.values()))

@app.route('/api/bet', methods=['POST'])
def place_bet():
    global current_bet
    data = request.json
    name = data.get('name', '').strip()
    amount = data.get('amount', 0)
    action = data.get('action', 'bet')  # bet, raise, call, fold
    description = data.get('description', '').strip()
    
    if not name or name not in users:
        return jsonify({'error': 'Invalid user'}), 400
    
    try:
        amount = float(amount)
        if amount < 0:
            return jsonify({'error': 'Amount cannot be negative'}), 400
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid amount'}), 400
    
    # Handle different actions
    if action == 'fold':
        bet_amount = 0
        action_type = 'folded'
    elif action == 'call':
        bet_amount = current_bet
        action_type = 'called'
    elif action == 'raise':
        if amount <= current_bet:
            return jsonify({'error': f'Raise must be higher than current bet (${current_bet:.2f})'}), 400
        bet_amount = amount
        current_bet = amount
        action_type = 'raised'
    else:  # bet
        bet_amount = amount
        if amount > current_bet:
            current_bet = amount
        action_type = 'bet'
    
    if bet_amount > users[name]['balance']:
        return jsonify({'error': 'Insufficient balance'}), 400
    
    # Deduct from balance
    users[name]['balance'] -= bet_amount
    
    # Record bet
    bet = {
        'id': len(bets) + 1,
        'name': name,
        'amount': bet_amount,
        'action': action_type,
        'description': description,
        'timestamp': datetime.now().isoformat()
    }
    bets.append(bet)
    
    # Advance turn (only if not fold)
    if action != 'fold':
        advance_turn()
    
    return jsonify({
        'bet': bet,
        'new_balance': users[name]['balance'],
        'current_bet': current_bet
    })

@app.route('/api/bets', methods=['GET'])
def get_bets():
    return jsonify(bets)

@app.route('/api/current-bet', methods=['GET'])
def get_current_bet():
    return jsonify({'current_bet': current_bet})

@app.route('/api/turn-info', methods=['GET'])
def get_turn_info():
    current_player = turn_order[current_turn_index] if turn_order else None
    return jsonify({
        'current_player': current_player,
        'turn_order': turn_order,
        'current_turn_index': current_turn_index
    })

def advance_turn():
    global current_turn_index
    if turn_order:
        current_turn_index = (current_turn_index + 1) % len(turn_order)

@app.route('/api/award-winner', methods=['POST'])
def award_winner():
    global current_bet, bets, current_turn_index
    data = request.json
    winner_name = data.get('winner', '').strip()
    
    if not winner_name or winner_name not in users:
        return jsonify({'error': 'Invalid winner'}), 400
    
    # Calculate total pot from all bets
    total_pot = sum(bet['amount'] for bet in bets)
    
    if total_pot == 0:
        return jsonify({'error': 'No pot to award'}), 400
    
    # Award pot to winner
    users[winner_name]['balance'] += total_pot
    
    # Reset for new cycle
    current_bet = 0
    bets = []  # Clear bets for new hand
    current_turn_index = 0  # Reset turn to first player
    
    return jsonify({
        'message': f'{winner_name} won ${total_pot:.2f}',
        'winner': winner_name,
        'amount': total_pot,
        'new_balance': users[winner_name]['balance']
    })

@app.route('/api/new-cycle', methods=['POST'])
def new_cycle():
    global current_bet, bets, current_turn_index
    # Reset current bet and clear bets for new hand, but keep users
    current_bet = 0
    bets = []
    current_turn_index = 0  # Reset turn to first player
    return jsonify({'message': 'New cycle started'})

@app.route('/api/reset', methods=['POST'])
def reset():
    global users, bets, current_bet, turn_order, current_turn_index
    users = {}
    bets = []
    current_bet = 0
    turn_order = []
    current_turn_index = 0
    return jsonify({'message': 'Reset successful'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)

