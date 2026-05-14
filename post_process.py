import os
import glob
import pandas as pd
import matplotlib.pyplot as plt

# 1. Setup paths and directories
results_path = "./results"
plot_dir = "./plots"
os.makedirs(plot_dir, exist_ok=True)
case_dirs = sorted(glob.glob(f"{results_path}/alpha_*"))
summary_data = []

print(f"{'Alpha':<10} | {'Cl (Corrected)':<15} | {'Cd (Physical)':<15}")
print("-" * 55)

# Function to read OpenFOAM forceCoeffs.dat safely
def read_force_data(filepath):
    # OpenFOAM Cols: 0:Time, 1:Cm, 2:Cd, 3:Cl
    return pd.read_csv(filepath, sep='\t', comment='#', header=None,
                       names=['Time', 'Cm', 'Cd', 'Cl'], usecols=[0, 1, 2, 3])

for folder in case_dirs:
    # Extract alpha (e.g., alpha_5p0 -> 5.0)
    alpha_str = folder.split('_')[-1].replace('p', '.')
    alpha_val = float(alpha_str)

    # Locate data file
    data_file = glob.glob(f"{folder}/postProcessing/forceCoeffs/*/forceCoeffs.dat")

    if data_file:
        df = read_force_data(data_file[0])

        # Averaging the last 50 iterations for stable results
        # LIFT: Flip the sign because simulation gave negative values for 'up'
        cl_avg = -1.0 * df['Cl'].tail(50).mean()
        # DRAG: Keep the sign to capture the transition to negative drag (thrust)
        cd_avg = df['Cd'].tail(50).mean()

        print(f"{alpha_val:<10.1f} | {cl_avg:<15.4f} | {cd_avg:<15.4f}")
        summary_data.append([alpha_val, cl_avg, cd_avg])

        # --- Time-History Plot for Validation ---
        plt.figure(figsize=(8, 4))
        plt.plot(df['Time'], -1.0 * df['Cl'], label='Lift (Cl)', color='blue')
        plt.plot(df['Time'], df['Cd'], label='Drag (Cd)', color='red')
        plt.axhline(0, color='black', lw=1, ls='--')
        plt.title(f'Convergence: α = {alpha_val}')
        plt.xlabel('Time (s)')
        plt.ylabel('Coefficient')
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.savefig(f"{plot_dir}/history_alpha_{alpha_str.replace('.', 'p')}.png")
        plt.close()

# 2. Final Summary Plots
if summary_data:
    res_df = pd.DataFrame(summary_data, columns=['alpha', 'Cl', 'Cd']).sort_values('alpha')
    res_df.to_csv(f"{results_path}/summary_CL_CD.csv", index=False)

    # --- Cl vs Alpha Plot ---
    plt.figure(figsize=(8, 5))
    plt.plot(res_df['alpha'], res_df['Cl'], 'o-', color='blue', label='Simulated Cl')
    plt.title('Lift Coefficient vs Spin Ratio (α)')
    plt.xlabel('α')
    plt.ylabel('Cl')
    plt.grid(True, ls='--')
    plt.savefig(f"{plot_dir}/Cl_vs_alpha.png")

    # --- Cd vs Alpha Plot (The "Thrust" Plot) ---
    plt.figure(figsize=(8, 5))
    plt.plot(res_df['alpha'], res_df['Cd'], 's-', color='red', label='Simulated Cd')
    plt.axhline(0, color='black', linewidth=1.5, linestyle='--') # Zero-Drag line
    plt.title('Drag Coefficient vs Spin Ratio (α)')
    plt.xlabel('α')
    plt.ylabel('Cd')
    plt.annotate('Thrust Regime', xy=(4.2, -0.1), color='darkred', weight='bold')
    plt.grid(True, ls='--')
    plt.savefig(f"{plot_dir}/Cd_vs_alpha.png")

    print(f"\nProcessing Complete. Graphs and CSV updated in {plot_dir}")
