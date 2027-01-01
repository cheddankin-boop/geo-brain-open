"""Minimal offline desktop interface for synthetic research."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from research.demo import export_demo
from research.synthetic import samples
from research.validation import validate_section

def main():
    root = tk.Tk()
    root.title("GEO BRAIN Open — Research Demo")
    root.geometry("600x410")
    root.minsize(480, 300)
    frame = ttk.Frame(root, padding=24)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text="GEO BRAIN Open", font=("Segoe UI", 20, "bold")).pack(anchor="w")
    ttk.Label(frame, text="Offline synthetic 2D section • Not a resource estimate").pack(anchor="w", pady=(4, 20))
    seed = tk.StringVar(value="42")
    spacing = tk.StringVar(value="8")
    status = tk.StringVar(value="Ready — no network required")
    fields = ttk.Frame(frame)
    fields.pack(fill="x")
    ttk.Label(fields, text="Random seed").grid(row=0, column=0, sticky="w", pady=6)
    ttk.Entry(fields, textvariable=seed).grid(row=0, column=1, sticky="ew")
    ttk.Label(fields, text="Spacing (m)").grid(row=1, column=0, sticky="w", pady=6)
    ttk.Combobox(fields, textvariable=spacing, values=("6", "8", "10"), state="readonly").grid(row=1, column=1, sticky="ew")
    fields.columnconfigure(1, weight=1)
    def save():
        try:
            s, step = int(seed.get()), int(spacing.get())
        except ValueError:
            messagebox.showerror("Invalid input", "Seed and spacing must be integers.", parent=root)
            return
        path = filedialog.asksaveasfilename(parent=root, defaultextension=".csv", filetypes=[("CSV", "*.csv")], confirmoverwrite=False)
        if not path:
            return
        try:
            count = export_demo(path, seed=s, spacing=step)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Export failed", str(exc), parent=root)
            return
        status.set(f"Exported {count} synthetic samples")
    def validate():
        try:
            s, step = int(seed.get()), int(spacing.get())
            if step not in (6, 8, 10):
                raise ValueError("Invalid spacing")
            result = validate_section(samples(seed=s, spacing=step))
        except ValueError as exc:
            messagebox.showerror("Validation failed", str(exc), parent=root)
            return
        status.set(f"Held-out drillholes: {result['drillholes']} | Samples: {result['samples']}\nMAE: {result['mae']:.3f} | RMSE: {result['rmse']:.3f} | Bias: {result['bias']:.3f} g/t")
    ttk.Button(frame, text="Export synthetic CSV", command=save).pack(anchor="w", pady=(18, 6))
    ttk.Button(frame, text="Run drillhole validation", command=validate).pack(anchor="w", pady=(0, 12))
    ttk.Label(frame, textvariable=status, wraplength=460).pack(anchor="w")
    root.mainloop()

if __name__ == "__main__":
    main()
