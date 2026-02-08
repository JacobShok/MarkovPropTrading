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
        """Convert state to hashable key"""
        return (round(balance, 2), round(peak, 2), day)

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

    def calculate_probability(self, win_rate=0.5):
        """Calculate pass probability for given parameters"""

        # Check if risk exceeds daily loss limit
        if not self.is_valid_trade(self.risk):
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

        while queue:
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

            # Explore win outcome
            win_balance = balance + self.reward
            win_peak = max(peak, win_balance)
            win_state = self.state_to_key(win_balance, win_peak, day + 1)
            if win_state not in visited:
                visited.add(win_state)
                queue.append(win_state)

            # Explore loss outcome
            loss_balance = balance - self.risk
            loss_peak = peak
            loss_state = self.state_to_key(loss_balance, loss_peak, day + 1)
            if loss_state not in visited:
                visited.add(loss_state)
                queue.append(loss_state)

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

        A = np.zeros((n, n))
        b_pass = np.zeros(n)
        b_blow = np.zeros(n)
        b_time = np.zeros(n)

        for idx, (balance, peak, day) in enumerate(transient_states):
            # Win outcome
            win_balance = balance + self.reward
            win_peak = max(peak, win_balance)
            win_state = self.state_to_key(win_balance, win_peak, day + 1)
            win_terminal = self.get_terminal_type(win_balance, win_peak, day + 1)

            if win_terminal == 'PASS':
                b_pass[idx] += win_rate * 1.0
            elif win_terminal == 'BLOW':
                b_blow[idx] += win_rate * 1.0
            elif win_terminal == 'TIME_FAIL':
                b_time[idx] += win_rate * 1.0
            else:
                win_idx = state_to_idx[win_state]
                A[idx, win_idx] += win_rate

            # Loss outcome
            loss_balance = balance - self.risk
            loss_peak = peak
            loss_state = self.state_to_key(loss_balance, loss_peak, day + 1)
            loss_terminal = self.get_terminal_type(loss_balance, loss_peak, day + 1)

            if loss_terminal == 'PASS':
                b_pass[idx] += (1 - win_rate) * 1.0
            elif loss_terminal == 'BLOW':
                b_blow[idx] += (1 - win_rate) * 1.0
            elif loss_terminal == 'TIME_FAIL':
                b_time[idx] += (1 - win_rate) * 1.0
            else:
                loss_idx = state_to_idx[loss_state]
                A[idx, loss_idx] += (1 - win_rate)

        # Solve system
        I = np.eye(n)

        try:
            prob_pass = np.linalg.solve(I - A, b_pass)
            prob_blow = np.linalg.solve(I - A, b_blow)
            prob_time = np.linalg.solve(I - A, b_time)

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

                # Calculate probabilities
                pass_prob, blow_prob, time_prob = sim.calculate_probability(win_rate)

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