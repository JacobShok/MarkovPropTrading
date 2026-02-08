"""
Prop Firm Challenge Optimizer
This script tests multiple prop firm challenges with different TP/SL/position size combinations
to find the optimal parameters that give the highest probability of passing.
"""

import numpy as np
from collections import deque
import pandas as pd
from datetime import datetime

class PropFirmChallenge:
    """Represents a single prop firm challenge configuration"""
    def __init__(self, name, starting_balance, profit_target, max_drawdown, max_days, daily_loss_limit=None):
        self.name = name
        self.starting_balance = starting_balance
        self.profit_target = profit_target
        self.max_drawdown = max_drawdown
        self.max_days = max_days if max_days > 0 else 9999
        self.daily_loss_limit = daily_loss_limit  # Max loss per day (for 50k eval)

class ChallengeSimulator:
    """Simulates and calculates probabilities for a given challenge and parameters"""

    def __init__(self, challenge, risk_amount, reward_amount):
        self.challenge = challenge
        self.risk = risk_amount
        self.reward = reward_amount

    def state_to_key(self, balance, peak, day):
        """Convert state to hashable key - round to nearest $10 to reduce state space"""
        return (round(balance, -1), round(peak, -1), day)

    def get_terminal_type(self, balance, peak, day):
        """Check if state is terminal and what type"""
        if balance >= self.challenge.profit_target:
            return 'PASS'
        mll = peak - self.challenge.max_drawdown
        if balance <= mll:
            return 'BLOW'
        if day >= self.challenge.max_days:
            return 'TIME_FAIL'
        return None

    def is_valid_trade(self, risk_amount):
        """Check if trade risk is within daily loss limit"""
        if self.challenge.daily_loss_limit is None:
            return True
        return risk_amount <= self.challenge.daily_loss_limit

    def calculate_probability(self, win_rate=0.5, debug=False, max_states=10000):
        """Calculate pass probability for given parameters with 2-trades-per-day strategy"""

        # Check if risk exceeds daily loss limit (need to check for 2 losses in one day)
        max_daily_risk = self.risk * 2  # Maximum possible loss is 2 trades
        if self.challenge.daily_loss_limit is not None and max_daily_risk > self.challenge.daily_loss_limit:
            return None, None, None

        # BFS to find all reachable states
        visited = set()
        queue = deque()

        start_state = self.state_to_key(self.challenge.starting_balance,
                                        self.challenge.starting_balance, 0)
        queue.append(start_state)
        visited.add(start_state)

        transient_states = []
        pass_states = []
        blow_states = []
        time_fail_states = []

        iterations = 0
        while queue:
            iterations += 1

            # Safety check to prevent infinite loops
            if len(visited) > max_states:
                if debug:
                    print(f"    WARNING: State limit reached ({max_states}), skipping this combination")
                return None, None, None

            # Progress indicator for very long computations
            if debug and iterations % 2000 == 0:
                print(f"    BFS iterations: {iterations}, Queue: {len(queue)}, Visited: {len(visited)}")

            balance, peak, day = queue.popleft()

            terminal_type = self.get_terminal_type(balance, peak, day)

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

            if day >= self.challenge.max_days:
                continue

            # THREE POSSIBLE DAILY OUTCOMES (2 trades per day):
            # 1. Reversal WINS (W): balance + reward, stop for the day
            # 2. Reversal LOSES, Continuation WINS (LW): only if still alive after first loss
            # 3. Reversal LOSES, Continuation LOSES (LL): only if still alive after first loss

            # Outcome 1: Reversal wins (probability = win_rate)
            outcome1_balance = balance + self.reward
            outcome1_peak = max(peak, outcome1_balance)
            outcome1_state = self.state_to_key(outcome1_balance, outcome1_peak, day + 1)
            if outcome1_state not in visited:
                visited.add(outcome1_state)
                queue.append(outcome1_state)

            # Check if we can take continuation trade after reversal loses
            # (i.e., first loss doesn't blow the account)
            balance_after_first_loss = balance - self.risk
            mll = peak - self.challenge.max_drawdown

            # Only explore outcomes 2 and 3 if we're still alive after first loss
            if balance_after_first_loss > mll:
                # Outcome 2: Reversal loses, Continuation wins (probability = (1-win_rate) * win_rate)
                outcome2_balance = balance_after_first_loss + self.reward
                outcome2_peak = max(peak, outcome2_balance)
                outcome2_state = self.state_to_key(outcome2_balance, outcome2_peak, day + 1)
                if outcome2_state not in visited:
                    visited.add(outcome2_state)
                    queue.append(outcome2_state)

                # Outcome 3: Both lose (probability = (1-win_rate) * (1-win_rate))
                outcome3_balance = balance_after_first_loss - self.risk
                outcome3_peak = peak  # Peak doesn't change on losses
                outcome3_state = self.state_to_key(outcome3_balance, outcome3_peak, day + 1)
                if outcome3_state not in visited:
                    visited.add(outcome3_state)
                    queue.append(outcome3_state)
            else:
                # If first loss blows account, both LW and LL lead to same terminal state
                # Just add the terminal blow state once for both scenarios
                blown_state = self.state_to_key(balance_after_first_loss, peak, day + 1)
                if blown_state not in visited:
                    visited.add(blown_state)
                    queue.append(blown_state)

        # Debug output
        if debug:
            print(f"    States explored: {len(visited)}, Transient: {len(transient_states)}, Pass: {len(pass_states)}, Blow: {len(blow_states)}")

        # If no transient states, return early
        if len(transient_states) == 0:
            start_terminal = self.get_terminal_type(self.challenge.starting_balance,
                                                     self.challenge.starting_balance, 0)
            if start_terminal == 'PASS':
                return 1.0, 0.0, 0.0
            elif start_terminal == 'BLOW':
                return 0.0, 1.0, 0.0
            else:
                return 0.0, 0.0, 1.0

        # Build transition matrix
        state_to_idx = {state: idx for idx, state in enumerate(transient_states)}
        n = len(transient_states)

        if debug:
            print(f"    Building transition matrix of size {n}x{n}...")

        A = np.zeros((n, n))
        b_pass = np.zeros(n)
        b_blow = np.zeros(n)
        b_time = np.zeros(n)

        for idx, (balance, peak, day) in enumerate(transient_states):
            # THREE POSSIBLE DAILY OUTCOMES (2 trades per day):
            # Outcome 1: Reversal WINS (W) - probability = win_rate
            outcome1_balance = balance + self.reward
            outcome1_peak = max(peak, outcome1_balance)
            outcome1_state = self.state_to_key(outcome1_balance, outcome1_peak, day + 1)
            # Use the rounded values from the state key for terminal check
            outcome1_balance_rounded, outcome1_peak_rounded, _ = outcome1_state
            outcome1_terminal = self.get_terminal_type(outcome1_balance_rounded, outcome1_peak_rounded, day + 1)
            prob1 = win_rate

            if outcome1_terminal == 'PASS':
                b_pass[idx] += prob1 * 1.0
            elif outcome1_terminal == 'BLOW':
                b_blow[idx] += prob1 * 1.0
            elif outcome1_terminal == 'TIME_FAIL':
                b_time[idx] += prob1 * 1.0
            else:
                outcome1_idx = state_to_idx[outcome1_state]
                A[idx, outcome1_idx] += prob1

            # Check if we can take continuation trade after reversal loses
            balance_after_first_loss = balance - self.risk
            mll = peak - self.challenge.max_drawdown

            if balance_after_first_loss > mll:
                # Outcome 2: Reversal LOSES, Continuation WINS (LW) - probability = (1-win_rate) * win_rate
                outcome2_balance = balance_after_first_loss + self.reward
                outcome2_peak = max(peak, outcome2_balance)
                outcome2_state = self.state_to_key(outcome2_balance, outcome2_peak, day + 1)
                # Use rounded values for terminal check
                outcome2_balance_rounded, outcome2_peak_rounded, _ = outcome2_state
                outcome2_terminal = self.get_terminal_type(outcome2_balance_rounded, outcome2_peak_rounded, day + 1)
                prob2 = (1 - win_rate) * win_rate

                if outcome2_terminal == 'PASS':
                    b_pass[idx] += prob2 * 1.0
                elif outcome2_terminal == 'BLOW':
                    b_blow[idx] += prob2 * 1.0
                elif outcome2_terminal == 'TIME_FAIL':
                    b_time[idx] += prob2 * 1.0
                else:
                    outcome2_idx = state_to_idx[outcome2_state]
                    A[idx, outcome2_idx] += prob2

                # Outcome 3: Both LOSE (LL) - probability = (1-win_rate) * (1-win_rate)
                outcome3_balance = balance_after_first_loss - self.risk
                outcome3_peak = peak
                outcome3_state = self.state_to_key(outcome3_balance, outcome3_peak, day + 1)
                # Use rounded values for terminal check
                outcome3_balance_rounded, outcome3_peak_rounded, _ = outcome3_state
                outcome3_terminal = self.get_terminal_type(outcome3_balance_rounded, outcome3_peak_rounded, day + 1)
                prob3 = (1 - win_rate) * (1 - win_rate)

                if outcome3_terminal == 'PASS':
                    b_pass[idx] += prob3 * 1.0
                elif outcome3_terminal == 'BLOW':
                    b_blow[idx] += prob3 * 1.0
                elif outcome3_terminal == 'TIME_FAIL':
                    b_time[idx] += prob3 * 1.0
                else:
                    outcome3_idx = state_to_idx[outcome3_state]
                    A[idx, outcome3_idx] += prob3
            else:
                # First loss blows the account - both LW and LL lead to blown account
                # Combined probability for any loss on reversal = (1 - win_rate)
                blown_terminal = self.get_terminal_type(balance_after_first_loss, peak, day + 1)
                prob_loss = 1 - win_rate

                if blown_terminal == 'BLOW':
                    b_blow[idx] += prob_loss * 1.0
                elif blown_terminal == 'PASS':  # Unlikely but check anyway
                    b_pass[idx] += prob_loss * 1.0
                elif blown_terminal == 'TIME_FAIL':
                    b_time[idx] += prob_loss * 1.0
                else:
                    # Should be terminal but handle just in case
                    blown_state = self.state_to_key(balance_after_first_loss, peak, day + 1)
                    if blown_state in state_to_idx:
                        blown_idx = state_to_idx[blown_state]
                        A[idx, blown_idx] += prob_loss

        # Solve system
        I = np.eye(n)

        if debug:
            print(f"    Solving linear systems...")

        try:
            prob_pass = np.linalg.solve(I - A, b_pass)
            prob_blow = np.linalg.solve(I - A, b_blow)
            prob_time = np.linalg.solve(I - A, b_time)

            if debug:
                print(f"    System solved successfully")

            start_idx = state_to_idx[start_state]
            return prob_pass[start_idx], prob_blow[start_idx], prob_time[start_idx]

        except np.linalg.LinAlgError:
            return None, None, None


def optimize_challenge(challenge, win_rates, rr_min=0.5, rr_max=3.0, rr_step=0.25,
                       position_size_min=0.005, position_size_max=0.03, position_size_step=0.005):
    """
    Test all combinations of parameters for a challenge and find the best.

    Parameters:
    - challenge: PropFirmChallenge object
    - win_rates: list of win rates to test (e.g., [0.40, 0.45, 0.50, 0.55, 0.60])
    - rr_min: minimum risk-reward ratio (e.g., 0.5 means 2:1 against you)
    - rr_max: maximum risk-reward ratio (e.g., 3.0 means 1:3 in your favor)
    - rr_step: step size for RR ratio
    - position_size_min: minimum position size as % of balance (e.g., 0.005 = 0.5%)
    - position_size_max: maximum position size as % of balance (e.g., 0.03 = 3%)
    - position_size_step: step size for position size
    """

    print(f"\n{'='*100}")
    print(f"OPTIMIZING: {challenge.name}")
    print(f"{'='*100}")
    print(f"Starting Balance: ${challenge.starting_balance:,}")
    print(f"Profit Target: ${challenge.profit_target:,} (+${challenge.profit_target - challenge.starting_balance:,})")
    print(f"Max Drawdown: ${challenge.max_drawdown:,}")
    print(f"Max Days: {challenge.max_days if challenge.max_days < 9999 else 'Unlimited'}")
    print(f"\nTesting parameters:")
    print(f"  Risk-Reward Ratios: {rr_min:.2f} to {rr_max:.2f} (step {rr_step})")
    print(f"  Position Sizes: {position_size_min*100:.2f}% to {position_size_max*100:.2f}% (step {position_size_step*100:.2f}%)")
    print(f"  Win Rates: {[f'{wr*100:.0f}%' for wr in win_rates]}")

    # Generate all combinations
    rr_ratios = np.arange(rr_min, rr_max + rr_step, rr_step)
    position_sizes = np.arange(position_size_min, position_size_max + position_size_step, position_size_step)

    total_combos = len(rr_ratios) * len(position_sizes) * len(win_rates)
    print(f"\nTotal combinations to test: {total_combos:,}")

    results = []
    combo_count = 0

    for win_rate in win_rates:
        print(f"\n{'─'*100}")
        print(f"Testing Win Rate: {win_rate*100:.0f}%")
        print(f"{'─'*100}")

        for pos_size in position_sizes:
            for rr in rr_ratios:
                combo_count += 1

                # Calculate actual dollar amounts
                risk_amount = challenge.starting_balance * pos_size
                reward_amount = risk_amount * rr

                # Create simulator
                sim = ChallengeSimulator(challenge, risk_amount, reward_amount)

                # Calculate probabilities (enable debug for first few to see state counts)
                debug_mode = (combo_count <= 3)
                pass_prob, blow_prob, time_prob = sim.calculate_probability(win_rate, debug=debug_mode)

                if pass_prob is not None:
                    results.append({
                        'win_rate': win_rate,
                        'position_size_pct': pos_size * 100,
                        'risk_reward_ratio': rr,
                        'risk_amount': risk_amount,
                        'reward_amount': reward_amount,
                        'pass_prob': pass_prob * 100,
                        'blow_prob': blow_prob * 100,
                        'time_fail_prob': time_prob * 100
                    })

                # Progress indicator
                if combo_count % 50 == 0:
                    print(f"  Progress: {combo_count}/{total_combos} ({combo_count/total_combos*100:.1f}%)", end='\r')

    print(f"\n\nCompleted testing {len(results)} valid combinations")

    if len(results) == 0:
        print("⚠️  No valid results found!")
        return None

    # Convert to DataFrame for analysis
    df = pd.DataFrame(results)

    # Find best combinations for each win rate
    print(f"\n{'='*100}")
    print(f"TOP 5 COMBINATIONS FOR EACH WIN RATE")
    print(f"{'='*100}")

    for wr in win_rates:
        wr_df = df[df['win_rate'] == wr].copy()
        wr_df = wr_df.sort_values('pass_prob', ascending=False).head(5)

        print(f"\n🎯 Win Rate: {wr*100:.0f}%")
        print(f"{'─'*100}")

        for idx, row in wr_df.iterrows():
            print(f"  #{wr_df.index.get_loc(idx)+1}: Pass Prob: {row['pass_prob']:.2f}% | "
                  f"RR: 1:{row['risk_reward_ratio']:.2f} | "
                  f"Pos Size: {row['position_size_pct']:.2f}% | "
                  f"Risk: ${row['risk_amount']:.2f} | Reward: ${row['reward_amount']:.2f}")

    # Find overall best
    best_overall = df.loc[df['pass_prob'].idxmax()]

    print(f"\n{'='*100}")
    print(f"🏆 BEST OVERALL COMBINATION")
    print(f"{'='*100}")
    print(f"Win Rate: {best_overall['win_rate']*100:.0f}%")
    print(f"Pass Probability: {best_overall['pass_prob']:.2f}%")
    print(f"Risk-Reward Ratio: 1:{best_overall['risk_reward_ratio']:.2f}")
    print(f"Position Size: {best_overall['position_size_pct']:.2f}%")
    print(f"Risk per trade: ${best_overall['risk_amount']:.2f}")
    print(f"Reward per trade: ${best_overall['reward_amount']:.2f}")
    print(f"Blow Probability: {best_overall['blow_prob']:.2f}%")
    print(f"Time Fail Probability: {best_overall['time_fail_prob']:.2f}%")

    # Save results to CSV
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"results_{challenge.name.replace(' ', '_')}_{timestamp}.csv"
    df.to_csv(filename, index=False)
    print(f"\n💾 Full results saved to: {filename}")

    return df, best_overall


def main():
    """Main function to run optimization"""

    print("="*100)
    print("PROP FIRM CHALLENGE OPTIMIZER")
    print("="*100)

    # Define challenges to test
    challenges = [
        PropFirmChallenge(
            name="25K_Eval",
            starting_balance=25000,
            profit_target=26250,      # $1,250 profit target
            max_drawdown=1000,        # $1k MLL (Max Loss Limit)
            max_days=30,              # 30 days max
            daily_loss_limit=None     # No DLL on 25k
        ),
        PropFirmChallenge(
            name="50K_Eval",
            starting_balance=50000,
            profit_target=53000,      # $3,000 profit target
            max_drawdown=2000,        # $2k MLL (Max Loss Limit)
            max_days=30,              # 30 days max
            daily_loss_limit=1200     # $1,200 DLL (Daily Loss Limit)
        ),
    ]

    # Define parameter ranges
    win_rates = [0.40, 0.45, 0.50, 0.55, 0.60]

    # RR from 2:1 against (0.5) to 1:3 favor (3.0)
    rr_min = 0.5   # 2:1 against you
    rr_max = 3.0   # 1:3 in your favor
    rr_step = 0.25

    # Position size from 0.5% to 3% of account
    position_size_min = 0.005  # 0.5%
    position_size_max = 0.03   # 3%
    position_size_step = 0.005 # 0.5% steps

    # Run optimization for each challenge
    all_results = {}

    for challenge in challenges:
        df, best = optimize_challenge(
            challenge=challenge,
            win_rates=win_rates,
            rr_min=rr_min,
            rr_max=rr_max,
            rr_step=rr_step,
            position_size_min=position_size_min,
            position_size_max=position_size_max,
            position_size_step=position_size_step
        )

        if df is not None:
            all_results[challenge.name] = (df, best)

    # Summary comparison
    print(f"\n{'='*100}")
    print(f"SUMMARY: BEST CONFIGURATION FOR EACH CHALLENGE")
    print(f"{'='*100}")

    for challenge_name, (df, best) in all_results.items():
        print(f"\n{challenge_name}:")
        print(f"  Best Pass Prob: {best['pass_prob']:.2f}% @ {best['win_rate']*100:.0f}% WR")
        print(f"  RR: 1:{best['risk_reward_ratio']:.2f} | Pos Size: {best['position_size_pct']:.2f}%")

    print(f"\n{'='*100}")
    print("OPTIMIZATION COMPLETE")
    print(f"{'='*100}")


if __name__ == "__main__":
    main()
