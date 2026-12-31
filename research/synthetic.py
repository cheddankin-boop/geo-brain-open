"""Independent synthetic example; not a resource estimate."""
import math
import random
import csv

def samples(seed=42, spacing=20, noise=0.35):
    if not 5 <= spacing <= 100 or not 0 <= noise <= 1:
        raise ValueError("Invalid parameters")
    rng = random.Random(seed)
    for x in range(spacing, 450, spacing):
        for z in range(0, 230, 2):
            d = x - (100 + 0.65*z + 24*math.sin(z/40))
            au = max(0, 0.12 + 5*math.exp(-d*d/180)
                     + 2.5*math.exp(-((x-330)**2+(z-100)**2)/1800)
                     + noise*(rng.random()-0.5)*3)
            yield x, z, au

if __name__ == "__main__":
    with open("synthetic_samples.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["x_m", "depth_m", "au_g_t"])
        writer.writerows(samples())
