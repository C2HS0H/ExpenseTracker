import tkinter as tk
from tkinter import ttk
import pandas as pd
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.dates import DateFormatter
import datetime as dt

PROJECTION_MIN_UNIQUE_DAYS = 30
CANDIDATE_WINDOWS = [2, 4, 6]

class AnalyticsWindow(tk.Toplevel):
    def __init__(self, master, db):
        super().__init__(master)
        self.db = db
        self.title("Analytics & Forecast")

        try:
            self.state('zoomed')
        except tk.TTclError:
            try:
                self.attributes('-zoomed', True)
            except tk.TclError:
                width = self.winfo_screenwidth() - 20
                height = self.winfo_screenheight() - 80
                self.geometry(f"{width}x{height}+0+0")

        main_frame = ttk.Frame(self, padding="5")
        main_frame.pack(expand=True, fill="both")
        main_frame.grid_rowconfigure(1, weight=1)
        main_frame.grid_columnconfigure(0, weight=1)
        main_frame.grid_columnconfigure(1, weight=1)

        prediction_frame = ttk.LabelFrame(main_frame, text="Spending Outlook", padding="5")
        prediction_frame.grid(row=0, column=0, columnspan=2, sticky="ew", padx=5, pady=5)
        self.prediction_label = ttk.Label(prediction_frame, text="Loading data...", font=("Segoe UI", 10))
        self.prediction_label_context = ttk.Label(prediction_frame, text="", font=("Segoe UI", 8, "italic"))
        self.prediction_label.pack(pady=(0, 2))
        self.prediction_label_context.pack()

        self.category_frame = ttk.LabelFrame(main_frame, text="Spending by Category", padding="5")
        self.category_frame.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
        self.line_frame = ttk.LabelFrame(main_frame, text="Monthly Spending Trend", padding="5")
        self.line_frame.grid(row=1, column=1, sticky="nsew", padx=5, pady=5)

        self.category_tooltip = None
        self.line_tooltip = None

        self.load_and_display_analytics()

    def load_and_display_analytics(self):
        records = self.db.fetch_record("SELECT item_price, purchase_date, category FROM expense_record")
        if not records:
            self.prediction_label.config(text="No expenses recorded yet. Start tracking to see your analytics!", foreground="white")
            return

        df = pd.DataFrame(records, columns=["price", "date", "category"])
        df["price"] = pd.to_numeric(df["price"], errors="coerce").fillna(0)
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df = df.dropna(subset=["date"])

        if df.empty:
            self.prediction_label.config(text="No valid expenses found.", foreground="orange")
            return

        forecast_data = self._get_adaptive_forecast(df)
        self._update_prediction_label(forecast_data)
        self._create_category_bar_chart(df)
        self._create_monthly_line_chart(forecast_data)

    def _run_walk_forward_validation(self, monthly_series, window_size):
        min_history_required = window_size + 1
        if len(monthly_series) < min_history_required: return float('inf')

        predictions, actuals = [], []
        for i in range(window_size, len(monthly_series)):
            train_set = monthly_series.iloc[:i]
            actual_value = monthly_series.iloc[i]
            prediction = train_set.tail(window_size).mean()
            predictions.append(prediction)
            actuals.append(actual_value)

        actuals, predictions = np.array(actuals), np.array(predictions)
        non_zero_mask = actuals != 0
        if not np.any(non_zero_mask): return 0
        return np.mean(np.abs((actuals[non_zero_mask] - predictions[non_zero_mask]) / actuals[non_zero_mask])) * 100

    def _get_days_in_next_month(self):
        today = dt.date.today()
        first_day_of_next_month = (today.replace(day=1) + dt.timedelta(days=32)).replace(day=1)
        last_day_of_next_month = (first_day_of_next_month + dt.timedelta(days=30)).replace(day=1) - dt.timedelta(days=1)
        return last_day_of_next_month.day

    def _get_adaptive_forecast(self, df):
        if df['date'].nunique() < PROJECTION_MIN_UNIQUE_DAYS:
            total_spend = df['price'].sum()
            num_days = (df['date'].max() - df['date'].min()).days + 1
            avg_daily_spend = total_spend / num_days if num_days > 0 else 0
            projection = avg_daily_spend * self._get_days_in_next_month()

            return {
                "actuals": df.set_index('date')['price'].resample('ME').sum(),
                "forecast_value": projection, "is_projection": True,
                "message": "This is a rough estimate. Accuracy will improve with more data."
            }

        df_monthly = df.set_index('date')['price'].resample('ME').sum()
        df_monthly = df_monthly[df_monthly > 0]
        if not df_monthly.empty and df_monthly.index.max().to_period('M') == pd.to_datetime('today').to_period('M'):
            df_monthly = df_monthly.iloc[:-1]

        min_required_months = min(CANDIDATE_WINDOWS) + 1
        if len(df_monthly) < min_required_months:
            return {
                "actuals": df_monthly, "forecast_value": None, "is_projection": True,
                "message": f"Need at least {min_required_months} complete months of data for a reliable forecast."
            }

        performance = {window: self._run_walk_forward_validation(df_monthly, window) for window in CANDIDATE_WINDOWS}
        best_window_size = min(performance, key=performance.get)
        forecast_next_month = df_monthly.tail(best_window_size).mean()

        forecast_series = []
        history = list(df_monthly.values)
        last_date = df_monthly.index.max()

        for _ in range(3):
            next_pred = np.mean(history[-best_window_size:])
            last_date += pd.offsets.MonthEnd(1)
            forecast_series.append((last_date, next_pred))
            history.append(next_pred)

        return {
            "actuals": df_monthly,
            "forecast_value": forecast_next_month, "is_projection": False,
            "forecast_series": forecast_series,
            "model_used": f"Dynamically Selected: {best_window_size}-Month SMA",
            "message": f"This model was chosen as the most accurate for your data (MAPE: {performance[best_window_size]:.2f}%)."
        }

    def _update_prediction_label(self, forecast_data):
        value = forecast_data.get('forecast_value')
        message = forecast_data.get('message', '')
        model_used = forecast_data.get('model_used', '')

        if value is not None:
            if forecast_data.get('is_projection'):
                self.prediction_label.config(text=f"Projected Spend for Next Month: ~₹{value:,.0f}", foreground="orange")
                self.prediction_label_context.config(text=message)
            else:
                self.prediction_label.config(text=f"Forecast for Next Month: ₹{value:,.2f}", foreground="cyan", font=("Segoe UI", 10, "bold"))
                self.prediction_label_context.config(text=f"({model_used}) - {message}")
        else:
            self.prediction_label.config(text="Awaiting More Data", foreground="orange")
            self.prediction_label_context.config(text=message)

    def _create_category_bar_chart(self, df):
        for widget in self.category_frame.winfo_children():
            widget.destroy()

        category_spending = df.groupby(df['category'].str.strip().str.title())["price"].sum().sort_values(ascending=True)
        if category_spending.empty:
            ttk.Label(self.category_frame, text="No category data to display.").pack(expand=True)
            return

        fig = Figure(figsize=(5, 4), dpi=100, facecolor="#2b2b2b")
        ax = fig.add_subplot(111)
        bars = ax.barh(category_spending.index, category_spending.values, color="#0078D4")
        ax.set_xlabel("Total Spent (₹)", color="white", fontsize=10)
        ax.tick_params(colors="white", labelsize=10)
        ax.grid(True, linestyle="--", alpha=0.5, axis='x')
        ax.set_facecolor("#3c3c3c")
        fig.tight_layout(pad=2.0)

        canvas = FigureCanvasTkAgg(fig, master=self.category_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(expand=True, fill="both")

        self.category_tooltip = ax.text(0, 0, '', transform=ax.transData, visible=False,
                                        bbox=dict(boxstyle='round,pad=0.5', fc='yellow', alpha=0.9),
                                        ha='left', va='center', color='black', zorder=5)

        def on_hover(event):
            visible = self.category_tooltip.get_visible()
            if event.inaxes == ax:
                for i, bar in enumerate(bars):
                    if bar.contains(event)[0]:
                        category = category_spending.index[i]
                        value = category_spending.values[i]
                        self.category_tooltip.set_position((bar.get_width(), bar.get_y() + bar.get_height() / 2))
                        self.category_tooltip.set_text(f'{category}\n₹{value:,.2f}')
                        self.category_tooltip.set_visible(True)
                        fig.canvas.draw_idle()
                        return
            if visible:
                self.category_tooltip.set_visible(False)
                fig.canvas.draw_idle()

        def on_leave(event):
            if self.category_tooltip.get_visible():
                self.category_tooltip.set_visible(False)
                fig.canvas.draw_idle()

        canvas.mpl_connect("motion_notify_event", on_hover)
        canvas.mpl_connect("axes_leave_event", on_leave)

    def _create_monthly_line_chart(self, forecast_data):
        for widget in self.line_frame.winfo_children():
            widget.destroy()

        actuals = forecast_data.get('actuals')
        forecast_series = forecast_data.get('forecast_series')
        forecast_dates = []
        forecast_values = []

        fig = Figure(figsize=(6, 4), dpi=100, facecolor="#2b2b2b")
        ax = fig.add_subplot(111)

        line_actual, line_forecast = None, None

        if actuals is not None and not actuals.empty:
            line_actual, = ax.plot(actuals.index, actuals.values, marker="o", color="#C81B5A", label="Actual Monthly Spending", picker=5) # picker=5 adds a tolerance for clicking

        if not forecast_data.get('is_projection') and forecast_series:
            forecast_dates, forecast_values = zip(*forecast_series)
            line_forecast, = ax.plot(forecast_dates, forecast_values, marker="o", linestyle="--", color="orange", label="Forecast", picker=5)
            if actuals is not None and not actuals.empty:
                ax.plot([actuals.index.max(), forecast_dates[0]], [actuals.iloc[-1], forecast_values[0]], linestyle="--", color="orange")

        ax.set_ylabel("Total Spent (₹)", color="white", fontsize=10)
        ax.tick_params(axis="x", colors="white", rotation=45, labelsize=10)
        ax.tick_params(axis="y", colors="white", labelsize=10)
        ax.grid(True, linestyle="--", alpha=0.5)
        ax.set_facecolor("#3c3c3c")
        ax.xaxis.set_major_formatter(DateFormatter("%b-%Y"))

        if line_actual or line_forecast:
            ax.legend(facecolor="#2b2b2b", edgecolor="white", labelcolor="white", fontsize=8)

        fig.tight_layout(pad=2.0)
        canvas = FigureCanvasTkAgg(fig, master=self.line_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(expand=True, fill="both")

        self.line_tooltip = ax.text(0, 0, '', transform=ax.transData, visible=False,
                                    bbox=dict(boxstyle='round,pad=0.5', fc='yellow', alpha=0.9),
                                    ha='center', va='bottom', color='black', zorder=5)

        def on_hover(event):
            visible = self.line_tooltip.get_visible()
            if event.inaxes == ax:
                hit = False
                if line_actual:
                    cont, ind = line_actual.contains(event)
                    if cont:
                        idx = ind['ind'][0]
                        date, value = actuals.index[idx], actuals.values[idx]
                        self.line_tooltip.set_position((date, value))
                        self.line_tooltip.set_text(f'{date.strftime("%b %Y")}\n₹{value:,.2f}')
                        self.line_tooltip.set_visible(True)
                        hit = True
                if line_forecast and not hit:
                    cont, ind = line_forecast.contains(event)
                    if cont:
                        idx = ind['ind'][0]
                        date, value = forecast_dates[idx], forecast_values[idx]
                        self.line_tooltip.set_position((date, value))
                        self.line_tooltip.set_text(f'{date.strftime("%b %Y")}\n₹{value:,.2f} (Forecast)')
                        self.line_tooltip.set_visible(True)
                        hit = True

                if hit or visible:
                     fig.canvas.draw_idle()
                if not hit and visible:
                    self.line_tooltip.set_visible(False)
                return

            if visible:
                self.line_tooltip.set_visible(False)
                fig.canvas.draw_idle()

        def on_leave(event):
            if self.line_tooltip.get_visible():
                self.line_tooltip.set_visible(False)
                fig.canvas.draw_idle()
        
        canvas.mpl_connect("motion_notify_event", on_hover)
        canvas.mpl_connect("axes_leave_event", on_leave)
