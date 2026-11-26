import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import sqlite3
from database import csv_to_database

DB_NAME = "inventory.db"

def load_table_preview(table_name):
    for row in tree.get_children():
        tree.delete(row)

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    cursor.execute(f"SELECT * FROM {table_name} LIMIT 20")
    rows = cursor.fetchall()

    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = [col[1] for col in cursor.fetchall()]

    tree["columns"] = columns
    tree["show"] = "headings"

    for col in columns:
        tree.heading(col, text=col)
        tree.column(col, width=100)

    for row in rows:
        tree.insert("", tk.END, values=row)

    conn.close()

def upload_csv():
    file_path = filedialog.askopenfilename(
        title="Select CSV file",
        filetypes=[("CSV files", "*.csv")]
    )

    if file_path:
        table_name = csv_to_database(file_path)
        status_label.config(
            text=f"Status: Table '{table_name}' created successfully"
        )
        load_table_preview(table_name)

root = tk.Tk()
root.title("AI Inventory Management")
root.geometry("700x500")

# Title
title = tk.Label(
    root,
    text="AI Inventory Management System",
    font=("Arial", 18)
)
title.pack(pady=10)

# Upload button
upload_btn = tk.Button(
    root,
    text="Upload CSV File",
    width=20,
    height=2,
    command=upload_csv
)
upload_btn.pack(pady=10)

# Status label
status_label = tk.Label(
    root,
    text="Status: Waiting for CSV upload",
    fg="blue"
)
status_label.pack(pady=5)

# Table preview
frame = tk.Frame(root)
frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

tree = ttk.Treeview(frame)
tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

scrollbar = ttk.Scrollbar(
    frame, orient="vertical", command=tree.yview
)
scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

tree.configure(yscrollcommand=scrollbar.set)

root.mainloop()
