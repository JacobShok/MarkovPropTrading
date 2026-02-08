"""
Prop Firm Challenge - With Time Limit
This calculates three outcomes: PASS, BLOW, or TIME FAIL

State space: (balance, peak_balance, day)
Absorbing states:
  - PASS: balance >= profit target
  - BLOW: balance <= peak - max_drawdown
  - TIME FAIL: day >= max_days and balance < profit_target
"""

import numpy as np
from collections import deque, defaultdict

def get_user_inputs():
    """Get challenge parameters from user"""
    print("="*80)
    print("PROP FIRM CHALLENGE CALCULATOR")
    print("="*80)
    print("\nEnter your challenge parameters:\n")

    starting_balance = float(input("Starting Balance ($): "))
    profit_target = float(input("Profit Target ($): "))

    # Validate profit target
    if profit_target <= starting_balance:
        print(f"\n⚠️  WARNING: Profit target (${profit_target:,.2f}) is not greater than starting balance (${starting_balance:,.2f})")
        print(f"   This means you already passed the challenge!")
        confirm = input("   Continue anyway? (y/n): ")
        if confirm.lower() != 'y':
            print("\nPlease re-enter your parameters.")
            return get_user_inputs()

    max_drawdown = float(input("Max Drawdown ($): "))
    max_days = int(input("Max Days (0 for unlimited): "))

    # If unlimited days, set a reasonable upper bound
    if max_days == 0:
        max_days = 9999
        print("   → Using unlimited days (will calculate until absorption)")

    risk = float(input("Risk per trade ($): "))
    reward = float(input("Reward per trade ($): "))

    # Validate risk/reward
    if risk <= 0 or reward <= 0:
        print("\n⚠️  ERROR: Risk and Reward must be positive values")
        return get_user_inputs()

    print(f"\n✓ Configuration loaded")
    print(f"  Risk:Reward Ratio = 1:{reward/risk:.2f}")
    print(f"  Profit needed: ${profit_target - starting_balance:,.2f} ({(profit_target/starting_balance - 1)*100:.1f}%)")
    print(f"  Max Drawdown: ${max_drawdown:,.2f} ({max_drawdown/starting_balance*100:.1f}%)")

    return starting_balance, profit_target, max_drawdown, max_days, risk, reward

# Global variables (will be set from user input)
STARTING_BALANCE = None
RISK = None
REWARD = None
PROFIT_TARGET = None
MAX_DRAWDOWN = None
MAX_DAYS = None

def state_to_key(balance, peak, day):
    """Convert state to hashable key"""
    return (balance, peak, day)

def get_terminal_type(balance, peak, day):
    """Check if state is terminal and what type"""
    if balance >= PROFIT_TARGET:
        return 'PASS'
    mll = peak - MAX_DRAWDOWN
    if balance <= mll:
        return 'BLOW'
    if day >= MAX_DAYS:
        return 'TIME_FAIL'
    return None

def solve_with_time_limit(win_rate=0.5):
    """
    Build and solve with time limit constraint.
    Now we have finite states due to day limit.
    """
    
    print(f"\n🔍 Discovering all reachable states (with {MAX_DAYS} day limit)...")
    
    visited = set()
    queue = deque()
    
    start_state = state_to_key(STARTING_BALANCE, STARTING_BALANCE, 0)
    queue.append(start_state)
    visited.add(start_state)
    
    transient_states = []
    pass_states = []
    blow_states = []
    time_fail_states = []
    
    # BFS to find all states
    while queue:
        balance, peak, day = queue.popleft()
        
        terminal_type = get_terminal_type(balance, peak, day)
        
        if terminal_type == 'PASS':
            pass_states.append((balance, peak, day))
            continue
        elif terminal_type == 'BLOW':
            blow_states.append((balance, peak, day))
            continue
        elif terminal_type == 'TIME_FAIL':
            time_fail_states.append((balance, peak, day))
            continue
        else:
            transient_states.append((balance, peak, day))
        
        # Don't explore beyond day limit
        if day >= MAX_DAYS:
            continue
        
        # Explore win outcome
        win_balance = balance + REWARD
        win_peak = max(peak, win_balance)
        win_state = state_to_key(win_balance, win_peak, day + 1)
        if win_state not in visited:
            visited.add(win_state)
            queue.append(win_state)
        
        # Explore loss outcome
        loss_balance = balance - RISK
        loss_peak = peak  # Peak doesn't change on loss
        loss_state = state_to_key(loss_balance, loss_peak, day + 1)
        if loss_state not in visited:
            visited.add(loss_state)
            queue.append(loss_state)
    
    print(f"   Found {len(transient_states)} transient states")
    print(f"   Found {len(pass_states)} pass states")
    print(f"   Found {len(blow_states)} blow states")
    print(f"   Found {len(time_fail_states)} time fail states")
    print(f"   Total states: {len(visited)}")
    
    # Build probability system
    state_to_idx = {state: idx for idx, state in enumerate(transient_states)}
    n = len(transient_states)

    # Build single transition matrix and three boundary vectors
    A = np.zeros((n, n))
    b_pass = np.zeros(n)
    b_blow = np.zeros(n)
    b_time = np.zeros(n)

    for idx, (balance, peak, day) in enumerate(transient_states):
        # Win outcome
        win_balance = balance + REWARD
        win_peak = max(peak, win_balance)
        win_state = state_to_key(win_balance, win_peak, day + 1)
        win_terminal = get_terminal_type(win_balance, win_peak, day + 1)

        if win_terminal == 'PASS':
            b_pass[idx] += win_rate * 1.0
        elif win_terminal == 'BLOW':
            b_blow[idx] += win_rate * 1.0
        elif win_terminal == 'TIME_FAIL':
            b_time[idx] += win_rate * 1.0
        else:
            # Transient state - add to transition matrix
            win_idx = state_to_idx[win_state]
            A[idx, win_idx] += win_rate

        # Loss outcome
        loss_balance = balance - RISK
        loss_peak = peak
        loss_state = state_to_key(loss_balance, loss_peak, day + 1)
        loss_terminal = get_terminal_type(loss_balance, loss_peak, day + 1)

        if loss_terminal == 'PASS':
            b_pass[idx] += (1 - win_rate) * 1.0
        elif loss_terminal == 'BLOW':
            b_blow[idx] += (1 - win_rate) * 1.0
        elif loss_terminal == 'TIME_FAIL':
            b_time[idx] += (1 - win_rate) * 1.0
        else:
            # Transient state - add to transition matrix
            loss_idx = state_to_idx[loss_state]
            A[idx, loss_idx] += (1 - win_rate)

    # Check if starting state is already terminal
    start_terminal = get_terminal_type(STARTING_BALANCE, STARTING_BALANCE, 0)
    if start_terminal:
        print(f"\n⚠️  Starting state is already terminal: {start_terminal}")
        if start_terminal == 'PASS':
            return 1.0, 0.0, 0.0
        elif start_terminal == 'BLOW':
            return 0.0, 1.0, 0.0
        else:  # TIME_FAIL
            return 0.0, 0.0, 1.0

    # Solve (I - A) * prob = b for each outcome type
    I = np.eye(n)

    print(f"\n🔢 Solving linear system...")
    try:
        prob_pass = np.linalg.solve(I - A, b_pass)
        prob_blow = np.linalg.solve(I - A, b_blow)
        prob_time = np.linalg.solve(I - A, b_time)

        # Get probability from starting state
        start_idx = state_to_idx[start_state]
        pass_probability = prob_pass[start_idx]
        blow_probability = prob_blow[start_idx]
        time_probability = prob_time[start_idx]

        return pass_probability, blow_probability, time_probability

    except np.linalg.LinAlgError:
        print("   ⚠️  Linear system is singular")
        return None, None, None

# Also calculate expected days to each outcome
def calculate_expected_days(win_rate=0.5):
    """Calculate expected number of days to reach each outcome"""
    
    visited = set()
    queue = deque()
    
    start_state = state_to_key(STARTING_BALANCE, STARTING_BALANCE, 0)
    queue.append(start_state)
    visited.add(start_state)
    
    transient_states = []
    outcome_days = {'PASS': [], 'BLOW': [], 'TIME_FAIL': []}
    
    while queue:
        balance, peak, day = queue.popleft()
        
        terminal_type = get_terminal_type(balance, peak, day)
        
        if terminal_type:
            # Terminal state - record it
            outcome_days[terminal_type].append(day)
            continue
        else:
            transient_states.append((balance, peak, day))
        
        if day >= MAX_DAYS:
            continue
        
        # Explore both outcomes
        for is_win in [True, False]:
            if is_win:
                new_balance = balance + REWARD
                new_peak = max(peak, new_balance)
            else:
                new_balance = balance - RISK
                new_peak = peak
            
            new_state = state_to_key(new_balance, new_peak, day + 1)
            if new_state not in visited:
                visited.add(new_state)
                queue.append(new_state)
    
    return outcome_days

def run_analysis():
    """Main analysis function"""
    global STARTING_BALANCE, RISK, REWARD, PROFIT_TARGET, MAX_DRAWDOWN, MAX_DAYS

    # Get user inputs
    STARTING_BALANCE, PROFIT_TARGET, MAX_DRAWDOWN, MAX_DAYS, RISK, REWARD = get_user_inputs()

    # Run analysis
    print("\n" + "="*80)
    print("ANALYZING CHALLENGE")
    print("="*80)
    print(f"Starting Balance: ${STARTING_BALANCE:,}")
    print(f"Profit Target: ${PROFIT_TARGET:,} (+${PROFIT_TARGET - STARTING_BALANCE:,})")
    print(f"Max Drawdown: ${MAX_DRAWDOWN:,} (TRAILING - from peak balance)")
    print(f"Risk per trade: ${RISK}")
    print(f"Reward per trade: ${REWARD} (1:{REWARD/RISK:.2f} RR)")
    print(f"Trades per day: 1")
    if MAX_DAYS < 9999:
        print(f"⏰ TIME LIMIT: {MAX_DAYS} days")
    else:
        print(f"⏰ TIME LIMIT: Unlimited")
    print("="*80)

    for wr in [0.40, 0.45, 0.50, 0.55, 0.60]:
        print(f"\n{'='*80}")
        print(f"WIN RATE: {wr*100:.0f}%")
        print(f"{'='*80}")

        pass_prob, blow_prob, time_prob = solve_with_time_limit(wr)

        if pass_prob is not None:
            print(f"\n✅ EXACT PROBABILITIES:")
            print(f"   ✓ PASS (hit profit target):     {pass_prob*100:.2f}%")
            print(f"   ✗ BLOW (hit trailing drawdown): {blow_prob*100:.2f}%")
            print(f"   ⏰ TIME FAIL (ran out of days):  {time_prob*100:.2f}%")
            print(f"   {'─'*50}")
            print(f"   Total: {(pass_prob + blow_prob + time_prob)*100:.2f}%")

            if abs((pass_prob + blow_prob + time_prob) - 1.0) < 0.0001:
                print(f"   ✓ Probabilities sum to 100% ✓")

            print(f"\n📊 INTERPRETATION:")
            success_rate = pass_prob
            fail_rate = blow_prob + time_prob

            print(f"   Overall SUCCESS rate: {success_rate*100:.2f}%")
            print(f"   Overall FAILURE rate: {fail_rate*100:.2f}%")

            if success_rate > fail_rate:
                ratio = success_rate / fail_rate
                print(f"   You are {ratio:.2f}x more likely to SUCCEED than FAIL")
            else:
                ratio = fail_rate / success_rate
                print(f"   You are {ratio:.2f}x more likely to FAIL than SUCCEED")

            expected_cost = 100 * fail_rate
            print(f"   Expected cost per passed eval: ${expected_cost:.2f}")

            # Expected number of attempts to pass
            if success_rate > 0:
                attempts_to_pass = 1 / success_rate
                print(f"   Expected attempts needed to pass: {attempts_to_pass:.2f}")
                print(f"   Total expected cost to pass: ${100 * attempts_to_pass:.2f}")
        else:
            print(f"   Could not solve")

    print("\n" + "="*80)
    print("ANALYSIS COMPLETE")
    print("="*80)

if __name__ == "__main__":
    run_analysis()