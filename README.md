# Prop Firm Challenge Optimizer

A mathematical approach to finding the best risk management combinations for passing proprietary trading firm evaluations. This repository uses probabilistic analysis (Markov Chain theory) to calculate exact pass probabilities for different trading strategies, helping traders optimize their risk-reward ratios and position sizing.

## The Math Behind It

This optimizer uses **Markov Chain theory with absorbing states** to model trading challenges as a probabilistic state machine. Instead of running thousands of Monte Carlo simulations, we calculate **exact probabilities** using linear algebra.

### How It Works

**State Representation**: Each trading scenario is modeled as a state `(Balance, Peak Balance, Day)` that transitions based on win/loss outcomes.

**Terminal States**:
- **PASS**: Hit the profit target
- **BLOW**: Hit the max drawdown limit
- **TIME_FAIL**: Run out of days without hitting target

**Method**: Breadth-first search explores all possible state transitions, then linear algebra solves for exact probabilities of reaching each terminal state.

**Parameters Tested**:
- **Win Rates**: 40%, 45%, 50%, 55%, 60%
- **Position Sizes**: 0.5% to 3.0% of account balance (0.5% increments)
- **Risk-Reward Ratios**: 0.5:1 to 3.0:1 (0.25 increments)

This generates 330 unique combinations per challenge, allowing us to find the mathematically optimal risk parameters.

---

## Evaluation Parameters

All results are based on **Lucid Prop Firm** evaluation rules:

| Challenge | Starting Balance | Profit Target | Max Drawdown | Max Days |
|-----------|-----------------|---------------|--------------|----------|
| **25K Eval** | $25,000 | $1,250 (+5%) | $1,000 (4%) | 30 |
| **50K Eval** | $50,000 | $3,000 (+6%) | $2,000 (4%) | 30 |

---

## Key Findings

### Strategy 1: One Trade Per Day

**Overview**: Conservative approach where traders take only one high-probability setup per day. This maximizes risk management and minimizes exposure.

#### 25K Evaluation - Best Overall Combination

**Win Rate: 60% | Pass Probability: 99.62%**
- Risk-Reward Ratio: **1:3.00**
- Position Size: **0.50%** of account
- Risk per trade: **$125**
- Reward per trade: **$375**
- Blow Probability: 0.35%
- Time Fail Probability: 0.03%

#### 25K Evaluation - Top 5 Combinations by Win Rate

**🎯 Win Rate: 40%**
| Rank | Pass Prob | RR Ratio | Pos Size | Risk | Reward |
|------|-----------|----------|----------|------|--------|
| #1 | 82.56% | 1:3.00 | 0.50% | $125.00 | $375.00 |
| #2 | 75.45% | 1:2.75 | 0.50% | $125.00 | $343.75 |
| #3 | 68.83% | 1:3.00 | 1.00% | $250.00 | $750.00 |
| #4 | 67.15% | 1:2.50 | 0.50% | $125.00 | $312.50 |
| #5 | 64.42% | 1:2.75 | 1.00% | $250.00 | $687.50 |

**🎯 Win Rate: 45%**
| Rank | Pass Prob | RR Ratio | Pos Size | Risk | Reward |
|------|-----------|----------|----------|------|--------|
| #1 | 92.03% | 1:3.00 | 0.50% | $125.00 | $375.00 |
| #2 | 88.19% | 1:2.75 | 0.50% | $125.00 | $343.75 |
| #3 | 82.91% | 1:2.50 | 0.50% | $125.00 | $312.50 |
| #4 | 77.87% | 1:3.00 | 1.00% | $250.00 | $750.00 |
| #5 | 74.97% | 1:2.25 | 0.50% | $125.00 | $281.25 |

**🎯 Win Rate: 50%**
| Rank | Pass Prob | RR Ratio | Pos Size | Risk | Reward |
|------|-----------|----------|----------|------|--------|
| #1 | 96.80% | 1:3.00 | 0.50% | $125.00 | $375.00 |
| #2 | 95.20% | 1:2.75 | 0.50% | $125.00 | $343.75 |
| #3 | 92.63% | 1:2.50 | 0.50% | $125.00 | $312.50 |
| #4 | 88.22% | 1:2.25 | 0.50% | $125.00 | $281.25 |
| #5 | 84.98% | 1:3.00 | 1.00% | $250.00 | $750.00 |

**🎯 Win Rate: 55%**
| Rank | Pass Prob | RR Ratio | Pos Size | Risk | Reward |
|------|-----------|----------|----------|------|--------|
| #1 | 98.85% | 1:3.00 | 0.50% | $125.00 | $375.00 |
| #2 | 98.33% | 1:2.75 | 0.50% | $125.00 | $343.75 |
| #3 | 97.37% | 1:2.50 | 0.50% | $125.00 | $312.50 |
| #4 | 95.52% | 1:2.25 | 0.50% | $125.00 | $281.25 |
| #5 | 91.75% | 1:2.00 | 0.50% | $125.00 | $250.00 |

**🎯 Win Rate: 60%**
| Rank | Pass Prob | RR Ratio | Pos Size | Risk | Reward |
|------|-----------|----------|----------|------|--------|
| #1 | 99.62% | 1:3.00 | 0.50% | $125.00 | $375.00 |
| #2 | 99.49% | 1:2.75 | 0.50% | $125.00 | $343.75 |
| #3 | 99.22% | 1:2.50 | 0.50% | $125.00 | $312.50 |
| #4 | 98.64% | 1:2.25 | 0.50% | $125.00 | $281.25 |
| #5 | 97.22% | 1:2.00 | 0.50% | $125.00 | $250.00 |

---

#### 50K Evaluation - Best Overall Combination

**Win Rate: 60% | Pass Probability: 99.50%**
- Risk-Reward Ratio: **1:3.00**
- Position Size: **0.50%** of account
- Risk per trade: **$250**
- Reward per trade: **$750**
- Blow Probability: 0.41%
- Time Fail Probability: 0.09%

#### 50K Evaluation - Top 5 Combinations by Win Rate

**🎯 Win Rate: 40%**
| Rank | Pass Prob | RR Ratio | Pos Size | Risk | Reward |
|------|-----------|----------|----------|------|--------|
| #1 | 76.52% | 1:3.00 | 0.50% | $250.00 | $750.00 |
| #2 | 68.32% | 1:2.75 | 0.50% | $250.00 | $687.50 |
| #3 | 64.59% | 1:3.00 | 1.00% | $500.00 | $1,500.00 |
| #4 | 60.58% | 1:2.50 | 0.50% | $250.00 | $625.00 |
| #5 | 59.46% | 1:3.00 | 1.50% | $750.00 | $2,250.00 |

**🎯 Win Rate: 45%**
| Rank | Pass Prob | RR Ratio | Pos Size | Risk | Reward |
|------|-----------|----------|----------|------|--------|
| #1 | 88.76% | 1:3.00 | 0.50% | $250.00 | $750.00 |
| #2 | 83.77% | 1:2.75 | 0.50% | $250.00 | $687.50 |
| #3 | 78.61% | 1:2.50 | 0.50% | $250.00 | $625.00 |
| #4 | 74.64% | 1:3.00 | 1.00% | $500.00 | $1,500.00 |
| #5 | 70.59% | 1:2.75 | 1.00% | $500.00 | $1,375.00 |

**🎯 Win Rate: 50%**
| Rank | Pass Prob | RR Ratio | Pos Size | Risk | Reward |
|------|-----------|----------|----------|------|--------|
| #1 | 95.42% | 1:3.00 | 0.50% | $250.00 | $750.00 |
| #2 | 93.08% | 1:2.75 | 0.50% | $250.00 | $687.50 |
| #3 | 90.46% | 1:2.50 | 0.50% | $250.00 | $625.00 |
| #4 | 84.08% | 1:2.25 | 0.50% | $250.00 | $562.50 |
| #5 | 82.69% | 1:3.00 | 1.00% | $500.00 | $1,500.00 |

**🎯 Win Rate: 55%**
| Rank | Pass Prob | RR Ratio | Pos Size | Risk | Reward |
|------|-----------|----------|----------|------|--------|
| #1 | 98.39% | 1:3.00 | 0.50% | $250.00 | $750.00 |
| #2 | 97.54% | 1:2.75 | 0.50% | $250.00 | $687.50 |
| #3 | 96.53% | 1:2.50 | 0.50% | $250.00 | $625.00 |
| #4 | 93.63% | 1:2.25 | 0.50% | $250.00 | $562.50 |
| #5 | 88.78% | 1:3.00 | 1.00% | $500.00 | $1,500.00 |

**🎯 Win Rate: 60%**
| Rank | Pass Prob | RR Ratio | Pos Size | Risk | Reward |
|------|-----------|----------|----------|------|--------|
| #1 | 99.50% | 1:3.00 | 0.50% | $250.00 | $750.00 |
| #2 | 99.26% | 1:2.75 | 0.50% | $250.00 | $687.50 |
| #3 | 98.97% | 1:2.50 | 0.50% | $250.00 | $625.00 |
| #4 | 98.00% | 1:2.25 | 0.50% | $250.00 | $562.50 |
| #5 | 95.83% | 1:2.00 | 0.50% | $250.00 | $500.00 |

---

### Strategy 2: Two Trades Per Day

**Overview**: Allows for a reversal trade + continuation trade strategy. More aggressive approach with higher position sizes possible.

**Daily Outcome States**:
- **W (Win)**: First trade wins → stop for the day
- **LW (Loss-Win)**: First trade loses, second trade wins
- **LL (Loss-Loss)**: Both trades lose

#### 25K Evaluation - Best Overall Combination

**Win Rate: 60% | Pass Probability: 94.07%**
- Risk-Reward Ratio: **1:3.00**
- Position Size: **1.00%** of account
- Risk per trade: **$250**
- Reward per trade: **$750**
- Blow Probability: 5.93%
- Time Fail Probability: 0.00%

#### 25K Evaluation - Top 5 Combinations by Win Rate

**🎯 Win Rate: 40%**
| Rank | Pass Prob | RR Ratio | Pos Size | Risk | Reward |
|------|-----------|----------|----------|------|--------|
| #1 | 68.84% | 1:3.00 | 1.00% | $250.00 | $750.00 |
| #2 | 64.42% | 1:2.75 | 1.00% | $250.00 | $687.50 |
| #3 | 64.00% | 1:3.00 | 3.00% | $750.00 | $2,250.00 |
| #4 | 64.00% | 1:2.75 | 3.00% | $750.00 | $2,062.50 |
| #5 | 64.00% | 1:3.00 | 2.50% | $625.00 | $1,875.00 |

**🎯 Win Rate: 45%**
| Rank | Pass Prob | RR Ratio | Pos Size | Risk | Reward |
|------|-----------|----------|----------|------|--------|
| #1 | 77.87% | 1:3.00 | 1.00% | $250.00 | $750.00 |
| #2 | 74.55% | 1:2.75 | 1.00% | $250.00 | $687.50 |
| #3 | 70.10% | 1:2.50 | 1.00% | $250.00 | $625.00 |
| #4 | 69.75% | 1:3.00 | 3.00% | $750.00 | $2,250.00 |
| #5 | 69.75% | 1:2.75 | 3.00% | $750.00 | $2,062.50 |

**🎯 Win Rate: 50%**
| Rank | Pass Prob | RR Ratio | Pos Size | Risk | Reward |
|------|-----------|----------|----------|------|--------|
| #1 | 84.98% | 1:3.00 | 1.00% | $250.00 | $750.00 |
| #2 | 82.65% | 1:2.75 | 1.00% | $250.00 | $687.50 |
| #3 | 79.41% | 1:2.50 | 1.00% | $250.00 | $625.00 |
| #4 | 75.56% | 1:3.00 | 1.50% | $375.00 | $1,125.00 |
| #5 | 75.41% | 1:2.75 | 1.50% | $375.00 | $1,031.25 |

**🎯 Win Rate: 55%**
| Rank | Pass Prob | RR Ratio | Pos Size | Risk | Reward |
|------|-----------|----------|----------|------|--------|
| #1 | 90.30% | 1:3.00 | 1.00% | $250.00 | $750.00 |
| #2 | 88.76% | 1:2.75 | 1.00% | $250.00 | $687.50 |
| #3 | 86.54% | 1:2.50 | 1.00% | $250.00 | $625.00 |
| #4 | 83.76% | 1:2.00 | 1.00% | $250.00 | $500.00 |
| #5 | 81.98% | 1:3.00 | 1.50% | $375.00 | $1,125.00 |

**🎯 Win Rate: 60%**
| Rank | Pass Prob | RR Ratio | Pos Size | Risk | Reward |
|------|-----------|----------|----------|------|--------|
| #1 | 94.07% | 1:3.00 | 1.00% | $250.00 | $750.00 |
| #2 | 93.13% | 1:2.75 | 1.00% | $250.00 | $687.50 |
| #3 | 91.70% | 1:2.50 | 1.00% | $250.00 | $625.00 |
| #4 | 90.12% | 1:2.00 | 1.00% | $250.00 | $500.00 |
| #5 | 87.25% | 1:3.00 | 1.50% | $375.00 | $1,125.00 |

---

#### 50K Evaluation - Best Overall Combination

**Win Rate: 60% | Pass Probability: 99.59%**
- Risk-Reward Ratio: **1:3.00**
- Position Size: **0.50%** of account
- Risk per trade: **$250**
- Reward per trade: **$750**
- Blow Probability: 0.41%
- Time Fail Probability: 0.00%

#### 50K Evaluation - Top 5 Combinations by Win Rate

**🎯 Win Rate: 40%**
| Rank | Pass Prob | RR Ratio | Pos Size | Risk | Reward |
|------|-----------|----------|----------|------|--------|
| #1 | 84.19% | 1:3.00 | 0.50% | $250.00 | $750.00 |
| #2 | 64.59% | 1:3.00 | 1.00% | $500.00 | $1,500.00 |
| #3 | 59.45% | 1:2.75 | 1.00% | $500.00 | $1,375.00 |
| #4 | 55.64% | 1:2.50 | 1.00% | $500.00 | $1,250.00 |
| #5 | 50.31% | 1:2.00 | 0.50% | $250.00 | $500.00 |

**🎯 Win Rate: 45%**
| Rank | Pass Prob | RR Ratio | Pos Size | Risk | Reward |
|------|-----------|----------|----------|------|--------|
| #1 | 92.81% | 1:3.00 | 0.50% | $250.00 | $750.00 |
| #2 | 74.64% | 1:3.00 | 1.00% | $500.00 | $1,500.00 |
| #3 | 73.36% | 1:2.00 | 0.50% | $250.00 | $500.00 |
| #4 | 70.59% | 1:2.75 | 1.00% | $500.00 | $1,375.00 |
| #5 | 67.67% | 1:2.50 | 1.00% | $500.00 | $1,250.00 |

**🎯 Win Rate: 50%**
| Rank | Pass Prob | RR Ratio | Pos Size | Risk | Reward |
|------|-----------|----------|----------|------|--------|
| #1 | 96.99% | 1:3.00 | 0.50% | $250.00 | $750.00 |
| #2 | 88.76% | 1:2.00 | 0.50% | $250.00 | $500.00 |
| #3 | 82.69% | 1:3.00 | 1.00% | $500.00 | $1,500.00 |
| #4 | 79.71% | 1:2.75 | 1.00% | $500.00 | $1,375.00 |
| #5 | 77.68% | 1:2.50 | 1.00% | $500.00 | $1,250.00 |

**🎯 Win Rate: 55%**
| Rank | Pass Prob | RR Ratio | Pos Size | Risk | Reward |
|------|-----------|----------|----------|------|--------|
| #1 | 98.83% | 1:3.00 | 0.50% | $250.00 | $750.00 |
| #2 | 96.16% | 1:2.00 | 0.50% | $250.00 | $500.00 |
| #3 | 88.78% | 1:3.00 | 1.00% | $500.00 | $1,500.00 |
| #4 | 86.71% | 1:2.75 | 1.00% | $500.00 | $1,375.00 |
| #5 | 85.42% | 1:2.50 | 1.00% | $500.00 | $1,250.00 |

**🎯 Win Rate: 60%**
| Rank | Pass Prob | RR Ratio | Pos Size | Risk | Reward |
|------|-----------|----------|----------|------|--------|
| #1 | 99.59% | 1:3.00 | 0.50% | $250.00 | $750.00 |
| #2 | 98.87% | 1:2.00 | 0.50% | $250.00 | $500.00 |
| #3 | 93.14% | 1:3.00 | 1.00% | $500.00 | $1,500.00 |
| #4 | 91.78% | 1:2.75 | 1.00% | $500.00 | $1,375.00 |
| #5 | 91.04% | 1:2.50 | 1.00% | $500.00 | $1,250.00 |

---

## The Scripts

### Python Analysis Scripts

**[src/1_trade_per_day.py](src/1_trade_per_day.py)**
Runs full optimization for the 1 trade per day strategy across all parameter combinations. Tests 330 combinations for both 25K and 50K evaluations and outputs CSV results with pass probabilities.

**[src/1_trade_per_day_general.py](src/1_trade_per_day_general.py)**
Interactive calculator designed for developers who want to experiment with custom challenge parameters. Prompts for user input and provides detailed probability analysis for any prop firm setup.

**[src/2_trade_per_day.py](src/2_trade_per_day.py)**
Runs full optimization for the 2 trades per day strategy. Models scenarios where traders take both reversal and continuation trades, calculating probabilities for W, LW, and LL daily outcomes.

---

### TradingView Pine Scripts

**[pine_scripts/Absorption_detector.pine](pine_scripts/Absorption_detector.pine)**
Detects institutional order flow absorption zones using volume z-score analysis, delta analysis, and wick rejection patterns.

**Key Features**:
- Volume anomaly detection (95th+ percentile)
- Approximates buying vs selling pressure
- 5-star confidence rating system
- Visual output: Color-coded bubbles (green = bullish absorption, red = bearish absorption)

---

**[pine_scripts/LVN_barlookback_based.pine](pine_scripts/LVN_barlookback_based.pine)**
Identifies Low Volume Nodes (LVN) - price levels with historically low trading volume that often act as support/resistance zones.

**Method**: Bar-count based analysis
**Visual output**: Horizontal blue lines marking LVN levels

---

**[pine_scripts/LVN_time_based.pine](pine_scripts/LVN_time_based.pine)**
Same LVN detection as above, but uses trading days instead of bar count for more consistent multi-timeframe analysis.

**Method**: Time-based (trading days)
**Visual output**: Horizontal lines marking LVN zones with price labels

---

**[pine_scripts/PA_volume_alignment.pine](pine_scripts/PA_volume_alignment.pine)**
Measures alignment between price action direction and volume delta to identify high-confidence trade setups vs divergence signals.

**Key Features**:
- Alignment score (0-100 scale)
- Color-coded signals: Green (strong bullish alignment), Red (weak/divergent), Orange (divergence alerts)
- Real-time dashboard with PA direction and volume delta metrics
- Histogram showing volume delta as percentage

---

## Important Notes

**Probabilistic Nature**: These results show statistical likelihoods, not guarantees. Even a 99% pass probability means there's still a 1% chance of failure.

**For Developers**: The `1_trade_per_day_general.py` script is specifically designed for experimentation. Use it to test custom challenge parameters, different prop firms, or unique risk scenarios.

**Combining Tools**: For best results, combine these mathematical insights with the Pine Script indicators. Use the probability analysis to set your risk parameters, then use the indicators to find high-quality trade setups that match those parameters.

**Key Takeaway**: The data consistently shows that **conservative position sizing (0.5-1.0%)** with **high risk-reward ratios (1:2.5 to 1:3.0)** provides the highest probability of passing prop firm challenges across all win rate scenarios.

**Can't Achieve 1:3 RR?** If your trading strategy cannot consistently achieve 1:3 risk-reward ratios even at 45-50% win rates, don't worry - the data shows excellent pass probabilities with **1:2 RR ratios** as well. For example, at 55% win rate with 1:2 RR and 0.5% position sizing, you still achieve 91.75% pass probability on the 25K eval (see tables above). The key is maintaining disciplined position sizing.
