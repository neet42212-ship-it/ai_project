import pandas as pd
import numpy as np
import os

def generate_synthetic_data(num_samples=1500):
    """
    Generates synthetic time-series data for system resource usage
    with a sliding window of history to capture trends.
    """
    print(f"Generating {num_samples} samples of time-series data...")
    
    t = np.linspace(0, 100, num_samples)
    
    # CPU: Sine waves + noise + spikes
    cpu = 50 + 20 * np.sin(t) + 10 * np.sin(t * 3.5) + np.random.normal(0, 5, num_samples)
    spike_indices = np.random.choice(num_samples, size=int(num_samples * 0.05), replace=False)
    cpu[spike_indices] += np.random.uniform(20, 40, size=len(spike_indices))
    cpu = np.clip(cpu, 0, 100)

    # RAM: Growth + cycle + noise
    ram = 40 + 10 * np.sin(t / 2) + t * 0.2 + np.random.normal(0, 2, num_samples)
    ram = np.clip(ram, 0, 100)
    
    # GPU: Bursty workload
    gpu = np.random.exponential(scale=15, size=num_samples)
    gpu_burst_indices = np.random.choice(num_samples, size=int(num_samples * 0.1), replace=False)
    gpu[gpu_burst_indices] += np.random.uniform(50, 80, size=len(gpu_burst_indices))
    gpu = np.clip(gpu, 0, 100)

    # Base DataFrame
    df = pd.DataFrame({'CPU': cpu, 'RAM': ram, 'GPU': gpu})

    # Create Sliding Window Features (t-2, t-1, t)
    # We want to predict t+1
    
    df['CPU_t-2'] = df['CPU'].shift(2)
    df['RAM_t-2'] = df['RAM'].shift(2)
    df['GPU_t-2'] = df['GPU'].shift(2)
    
    df['CPU_t-1'] = df['CPU'].shift(1)
    df['RAM_t-1'] = df['RAM'].shift(1)
    df['GPU_t-1'] = df['GPU'].shift(1)
    
    df['CPU_t'] = df['CPU']
    df['RAM_t'] = df['RAM']
    df['GPU_t'] = df['GPU']

    # Targets (t+1)
    df['Target_CPU'] = df['CPU'].shift(-1)
    df['Target_RAM'] = df['RAM'].shift(-1)
    df['Target_GPU'] = df['GPU'].shift(-1)

    # Drop NA rows caused by shifting
    df.dropna(inplace=True)
    
    # Select final columns in order
    final_cols = [
        'CPU_t-2', 'RAM_t-2', 'GPU_t-2',
        'CPU_t-1', 'RAM_t-1', 'GPU_t-1',
        'CPU_t', 'RAM_t', 'GPU_t',
        'Target_CPU', 'Target_RAM', 'Target_GPU'
    ]
    df = df[final_cols].round(2)

    os.makedirs(os.path.dirname(__file__), exist_ok=True)
    output_path = os.path.join(os.path.dirname(__file__), 'system_usage.csv')
    df.to_csv(output_path, index=False)
    
    print(f"Data saved successfully to {output_path}")
    print(df.head())

if __name__ == "__main__":
    generate_synthetic_data()
