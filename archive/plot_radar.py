import matplotlib.pyplot as plt
import numpy as np


labels = ['Tech\nQuality', 'Data\nConsistency', 'User\nExperience', 'LLM Eval']

num_vars = len(labels)
angles = np.linspace(0, 2 * np.pi, num_vars, endpoint=False).tolist()
angles += angles[:1] 


# T = 0.1
baseline_01 = [62.50, 37.59, 97.93, 72.00]
without_feedback_01 = [97.47, 45.95, 93.93, 80.00]
sota_01 = [97.48, 45.95, 97.93, 82.00]

# T = 0.8
baseline_08 = [61.21, 42.41, 56.40, 65.00]
without_feedback_08 = [97.73, 45.12, 89.85, 82.00]
sota_08 = [97.73, 45.12, 93.93, 80.00]

# 归一化
def normalize(scores):
    return [s / 100 for s in scores] + [scores[0] / 100] 

configs_01 = {
    "Baseline": normalize(baseline_01),
    "Without Feedback": normalize(without_feedback_01),
    "SOTA": normalize(sota_01)
}

configs_08 = {
    "Baseline": normalize(baseline_08),
    "Without Feedback": normalize(without_feedback_08),
    "SOTA": normalize(sota_08)
}


fig, (ax1, ax2) = plt.subplots(1, 2, subplot_kw=dict(polar=True), figsize=(12, 6))

def plot_radar(ax, config_scores, title):
    for label, values in config_scores.items():
        ax.plot(angles, values, label=label, marker='o')
        ax.fill(angles, values, alpha=0.1)
    ax.set_thetagrids(np.degrees(angles[:-1]), labels)
    ax.set_ylim(0, 1)
    ax.set_title(title, pad=20)
    ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1))

plot_radar(ax1, configs_01, "T = 0.1")
plot_radar(ax2, configs_08, "T = 0.8")

plt.tight_layout()
plt.savefig("radar_compare_t01_t08.png", dpi=300)
plt.show()
