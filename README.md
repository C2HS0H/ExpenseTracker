# 💰 Daily Expense Tracker

A simple desktop application built with **Python (Tkinter)** to help you manage your daily expenses.  
You can add, update, and delete expenses, view your total spending, check your remaining balance, and analyze your expenses with interactive charts — all in a clean, modern UI.

<div align="center">
<img src="https://i.ibb.co/DHfspgLn/python-O6snu-BINOK.png" width="500" height="400"/>
<img src="https://i.ibb.co/js72F8n/python-Fcn2-O6-Bel-H.png" width="650" height="360"/>
</div>

---

## ✨ Features

- **Add, Update, Search & Delete:** Easily manage your expense records with full CRUD functionality.
- **Comprehensive Table View:** See all expenses in a clean, organized table with item names, prices, dates, and categories.
- **At-a-Glance Financials:** Instantly view your total spending and remaining monthly balance.
- **Receipt Scanning (OCR):** Upload receipt images and automatically extract items and prices to add expenses faster.
- **Persistent & Local Storage:** All your data is stored securely on your own machine using **SQLite**.
- **Intelligent Analytics & Forecasting Window:**
  - **Spending by Category:** Visualize where your money is going with a clear, automatically generated bar chart.
  - **Monthly Spending Trends:** Track your spending habits over time with an interactive line chart showing your historical data.
  - **Adaptive Forecasting:** Get a reliable forecast for next month’s expenses using a powerful, self-tuning model:
    - **Automatic Model Selection:** The system runs a "model showdown" in the background, testing multiple **Simple Moving Average (SMA)** models to find the one that is empirically the most accurate for your unique spending data.
    - **Handles All Data Levels:**
      - For new users, it provides a simple **Daily Rate Projection** to give an immediate estimate.
      - For established users, it uses the dynamically selected model to provide a robust forecast, ignoring outlier months and "shock" events.
    - **Transparent & Honest:** The dashboard tells you exactly which model was selected and why, so you can trust the numbers.
- **Beautiful Dark Theme UI:** A modern, easy-on-the-eyes interface with intuitive emoji buttons.
- **Cross-Platform:** Works seamlessly on Windows, macOS, and Linux.

---

## 🚀 Installation

1. Clone the repository:

   ```bash
   git clone https://github.com/C2HS0H/ExpenseTracker.git
   cd ExpenseTracker
   ```

2. Install required dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Run the app:
   ```bash
   python main.py
   ```

## 📦 Build as EXE (Windows)

You can package the app into a standalone `.exe` using **PyInstaller**:

```bash
pyinstaller --onefile --windowed --collect-all babel --collect-all tkcalendar main.py
```

The executable will be available in the `dist/` folder.

---

## 📄 License

This project is licensed under the MIT License — feel free to use and modify it.
