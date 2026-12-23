# Research Paper & Novelty Guide: AMORA for UAV Resource Allocation

Use this guide directly when writing the **Abstract, Introduction, Novelty/Contributions, System Model, Methodology, Evaluation, and Discussion** sections of your college research paper or viva presentation. Every formula and numerical result below matches the exact code and CSV outputs in this repository.

---

## 1. Suggested Paper Title Ideas
1. *AMORA: State-Adaptive Multi-Objective Resource Allocation for Lifetime-Aware UAV Edge Computing*
2. *Adaptive Multi-Objective Task Offloading in Heterogeneous UAV-Assisted Edge Networks*

---

## 2. How to Articulate the Novelty (Problem Gap -> Contribution)

### What Existing Baselines Get Wrong
- **Greedy Channel/Throughput Offloading (`GreedyThroughputAllocator`):** Always picks the UAV with the highest instantaneous Shannon rate (e.g., UAV 4 with 20 MHz bandwidth and 3.0 GHz CPU). While single-task latency is low, it creates severe spatial/compute hot spots (`Jain Fairness = 0.5882` in 10-task single-slot; `0.4459` across multi-slot missions) and drains critical UAVs rapidly (`First Depletion Slot = 14.10`).
- **Round-Robin (`RoundRobinAllocator`):** Achieves high load uniformity (`0.9017` single-slot fairness) at the cost of ignoring wireless channel quality, deadline slack, and battery state—producing the worst average delay (`7.11 s` vs `5.18 s`), highest energy per task (`15.95 J` vs `13.29 J` in 10-task run), and premature exhaustion of weak-battery UAVs (`15.20` slots).
- **Static Priority / Fixed-Weight Multi-Objective (`PriorityAllocator`, `StaticMOAllocator`):** Uses fixed weights per priority class. Once UAV batteries drop or compute utilization climbs, static weights cannot shift priority toward energy conservation or load relief.

### Core Novelty of AMORA (`AMORAAllocator`)
AMORA bridges QoS latency guarantees, energy sustainability, and fleet fairness through **four concrete innovations**:

1. **Strict Feasibility-Gated Multi-Objective Scoring (`evaluate_candidate`):**
   Every candidate UAV $u$ for task $t$ is gated by four hard physical/QoS constraints before ranking: (i) alive battery ($B_u > 0$), (ii) slot CPU cycle capacity ($L_u + C_t \le f_u \cdot T_{\text{slot}}$), (iii) sufficient residual energy ($B_u \ge \Delta B_{u,t}$), and (iv) strict deadline compliance ($D_{u,t} \le D_{\max,t}$).

2. **Joint Energy-Efficiency + Post-Task Residual Battery Score (`compute_subscores`):**
   Rather than scoring only raw task energy, AMORA defines the energy-sustainability sub-objective as:
   $$S_{\text{eng}}(u, t) = 0.5 \cdot \frac{1}{1 + E(u, t)/E_{\text{ref}}} + 0.5 \cdot \max\!\left(0,\, \frac{B_u - \Delta B_{u,t}}{100}\right)$$
   where $E_{\text{ref}} = 15.0\text{ J}$. This explicitly couples *instantaneous energy efficiency* with *post-task battery health*, preventing low-battery UAVs from being selected when healthier alternatives exist.

3. **Triple-Trigger State-Adaptive Weight Modulation (`calculate_adaptive_weights`):**
   Starting from priority-conditioned base weights $\mathbf{w}^{(0)}_p$ (`High`: delay-heavy `0.45`; `Medium`: balanced; `Low`: energy/load-heavy `0.35`/`0.30`), AMORA dynamically adapts weights using:
   - **Deadline Urgency:** $\delta_t = \text{clip}(1 - D_{\max,t}/60,\, 0,\, 1) \implies w_{\text{del}} \mathrel{+}= 0.20\,\delta_t$
   - **Weakest-UAV-Aware Battery Stress:** $\bar{d}_B = 0.65(1 - B_{\min}/100) + 0.35(1 - \bar{B}/100) \implies w_{\text{eng}} \mathrel{+}= 0.40\,\bar{d}_B$
   - **Fleet CPU Congestion:** $\bar{\rho} = \frac{1}{|\mathcal{U}|}\sum_u \min(L_u / L_{\max,u}, 1) \implies w_{\text{load}} \mathrel{+}= 0.25\,\bar{\rho}$
   followed by $\ell_1$ normalization ($\sum_k w_k = 1$).

4. **Pareto-Consistent Unified Weight Vector:**
   Unlike naive per-UAV weight adaptation (which can accidentally reward a weak UAV when a high-value subscore receives a higher weight), AMORA computes $\mathbf{w}(t, \mathcal{U})$ at the task-and-fleet level and scores all candidate UAVs under the same normalized vector, guaranteeing strict multi-attribute utility consistency.

---

## 3. System Model Equations (For Your Methodology Section)

Implemented in [priority_allocator.py](priority_allocator.py):

- **3D Distance & Elevation Angle:**
  $$d_{u,t} = \sqrt{(x_u - x_t)^2 + (y_u - y_t)^2 + h_u^2}, \qquad \theta_{u,t} = \arctan\!\left(\frac{h_u}{\sqrt{(x_u - x_t)^2 + (y_u - y_t)^2}}\right)$$
- **Probabilistic Urban Air-to-Ground LoS Path Loss ($a=9.61, b=0.16, f_c=2\text{ GHz}, \eta_{\text{LoS}}=1\text{ dB}, \eta_{\text{NLoS}}=20\text{ dB}$):**
  $$P_{\text{LoS}}(\theta) = \frac{1}{1 + a \exp(-b(\theta - a))}, \qquad \overline{PL}_{u,t} = \text{FSPL}(d_{u,t}) + P_{\text{LoS}}(\theta)\eta_{\text{LoS}} + (1 - P_{\text{LoS}}(\theta))\eta_{\text{NLoS}}$$
- **Shannon Link Throughput:**
  $$R_{u,t} = B_u \log_2\!\left(1 + \frac{P_{\text{rx}}(u, t)}{N_0(u)}\right), \quad N_{\text{dBm}} = -174 + 10\log_{10}(B_u) + \text{NF}_u$$
- **End-to-End Delay & Energy ($P_{\text{cpu}} = 5.0\text{ W}$):**
  $$D_{u,t} = \frac{8 \cdot \text{Size}_{\text{MB}}}{R_{u,t}\text{ (Mbps)}} + \frac{C_t}{f_u}, \qquad E_{u,t} = P_{\text{tx},u}\cdot D_{\text{tx}}(u,t) + P_{\text{cpu}}\cdot D_{\text{comp}}(u,t)$$

---

## 4. Key Experimental Results & Talking Points

### Talking Point 1: Network Lifetime Extension (+43% to +61%)
In the 50-mission multi-slot evaluation ([multislot_summary.csv](multislot_summary.csv), [plots/multislot_lifetime.png](plots/multislot_lifetime.png)), where each mission runs 40 consecutive 10 s slots of 10 spatially distributed tasks:
- **Greedy Throughput** suffers first UAV depletion at slot **14.10**, **Round-Robin** at **15.20**, **Priority-Based** at **15.92**, **Static-MO** at **22.36**, and **AMORA** at **22.76** (+61.4% over Greedy, +49.7% over Round-Robin, +43.0% over Priority, all $p < 0.0001$ via paired t-test & Wilcoxon signed-rank test).

### Talking Point 2: Ablation Proof (Adaptive Weights vs. Static Weights)
Comparing `AMORAAllocator` against `StaticMOAllocator` (identical sub-scores and base weights, adaptive modulation disabled) in [statistical_tests_multislot.csv](statistical_tests_multislot.csv):
- AMORA achieves statistically significant improvements in both **First Depletion Slot** (`22.76` vs `22.36`, Wilcoxon $p = 0.000105$) and **Average Jain's Fairness Index** (`0.5814` vs `0.5747`, Wilcoxon $p = 2\times 10^{-6}$), confirming that dynamic weight adaptation—not just multi-objective scoring alone—drives the lifetime and fairness gains.

### Talking Point 3: Overload Resilience & QoS Preservation
In the 100-seed spatial scaling study ([repeated_experiment_results.csv](repeated_experiment_results.csv), [plots/scaling_comparison.png](plots/scaling_comparison.png)):
- Under severe congestion (`50` tasks/slot), AMORA achieves the highest overall task admission rate (**45.58%** vs Greedy **43.96%**, $p < 10^{-6}$; Priority **44.80%**, $p = 0.001415$) and the lowest energy per successful task (**11.56 J**).
- Across the multi-slot mission, AMORA delivers the lowest **High-Priority Average Delay** (**5.1092 s**) among all five allocators while outperforming Greedy (`66.76%`) and Priority (`66.40%`) on **High-Priority Success Rate** (**67.44%**, $p \le 0.0108$).

---

## 5. Honest Scope & Limitations (Great for "Future Work" Section)
- **Single-hop static UAV hovering:** UAV positions `(x, y, altitude)` remain fixed across slots; future work can couple AMORA with 3D trajectory optimization.
- **Independent slot CPU horizon:** CPU load resets per 10 s slot while battery persists; future work can introduce continuous task queues with preemption.
- **Centralized controller:** Assumes global fleet state visibility at the orchestrator; decentralized multi-agent RL / auction variants are natural extensions.
