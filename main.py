import tkinter as tk
from tkinter import ttk, messagebox

import api
import db

BASE_CURRENCY = "RUB"


class CurrencyConverterApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Кредитный калькулятор и конвертер валют")
        self.geometry("560x640")
        self.resizable(False, False)

        self.loan_var = tk.StringVar()
        self.loan_time_var = tk.StringVar()
        self.annual_interest_var = tk.StringVar()
        self.base_var = tk.StringVar(value=BASE_CURRENCY)
        self.target_var = tk.StringVar()

        self.create_widgets()
        db.init_db()

    def create_widgets(self):
        pad = {"padx": 10, "pady": 5}

        ttk.Label(self, text="Сумма кредита (руб.):").grid(row=0, column=0, sticky="w", **pad)
        ttk.Entry(self, textvariable=self.loan_var).grid(row=0, column=1, sticky="ew", **pad)

        ttk.Label(self, text="Срок кредита (мес.):").grid(row=1, column=0, sticky="w", **pad)
        ttk.Entry(self, textvariable=self.loan_time_var).grid(row=1, column=1, sticky="ew", **pad)

        ttk.Label(self, text="Процентная ставка (% в год):").grid(row=2, column=0, sticky="w", **pad)
        ttk.Entry(self, textvariable=self.annual_interest_var).grid(row=2, column=1, sticky="ew", **pad)

        ttk.Button(self, text="Рассчитать кредит", command=self.calculate_loan).grid(
            row=3, column=0, columnspan=2, sticky="ew", **pad
        )

        self.monthly_label = ttk.Label(self, text="Ежемесячный платёж: —")
        self.monthly_label.grid(row=4, column=0, columnspan=2, sticky="w", **pad)
        self.loan_sum_label = ttk.Label(self, text="Сумма всех платежей: —")
        self.loan_sum_label.grid(row=5, column=0, columnspan=2, sticky="w", **pad)
        self.interest_label = ttk.Label(self, text="Начисленные проценты: —")
        self.interest_label.grid(row=6, column=0, columnspan=2, sticky="w", **pad)

        ttk.Separator(self, orient="horizontal").grid(row=7, column=0, columnspan=2, sticky="ew", pady=8)

        ttk.Label(self, text="Базовая валюта:").grid(row=8, column=0, sticky="w", **pad)
        ttk.Label(self, textvariable=self.base_var, font=("Arial", 10, "bold")).grid(
            row=8, column=1, sticky="w", **pad
        )

        ttk.Label(self, text="Искомая валюта:").grid(row=9, column=0, sticky="w", **pad)
        self.target_entry = ttk.Combobox(self, textvariable=self.target_var, state="readonly")
        self.target_entry.grid(row=9, column=1, sticky="ew", **pad)

        ttk.Button(self, text="Конвертировать", command=self.convert).grid(
            row=10, column=0, columnspan=2, sticky="ew", **pad
        )
        self.result_label = ttk.Label(self, text="Результат: —")
        self.result_label.grid(row=11, column=0, columnspan=2, sticky="w", **pad)

        ttk.Button(self, text="Обновить курсы валют", command=self.update_db).grid(
            row=12, column=0, columnspan=2, sticky="ew", **pad
        )

        ttk.Label(self, text="Лог действий:").grid(row=13, column=0, sticky="w", **pad)
        self.log_text = tk.Text(self, height=8, state="disabled")
        self.log_text.grid(row=14, column=0, columnspan=2, sticky="nsew", **pad)

        self.columnconfigure(1, weight=1)
        self.rowconfigure(14, weight=1)

    def log(self, message: str) -> None:
        self.log_text.configure(state="normal")
        self.log_text.insert("end", message + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def is_loan_invalid(self, value: float, message: str) -> bool:
        if value <= 0:
            messagebox.showwarning("Ошибка ввода", message)
            return True
        return False

    def calculate_loan(self) -> None:
        try:
            loan = float(self.loan_var.get().replace(",", "."))
            months = int(self.loan_time_var.get())
            annual_rate = float(self.annual_interest_var.get().replace(",", "."))
        except ValueError:
            messagebox.showwarning("Ошибка ввода", "Введите корректные числа.")
            return
        if self.is_loan_invalid(loan, "Сумма кредита должна быть больше 0."):
            return
        if self.is_loan_invalid(months, "Срок кредита должен быть больше 0."):
            return
        if self.is_loan_invalid(annual_rate, "Процентная ставка должна быть больше 0."):
            return

        monthly_rate = annual_rate / 100 / 12
        if monthly_rate == 0:
            monthly_payment = loan / months
        else:
            k = (1 + monthly_rate) ** months
            monthly_payment = loan * monthly_rate * k / (k - 1)
        total = monthly_payment * months
        interest = total - loan

        self.monthly_label.configure(text=f"Ежемесячный платёж: {monthly_payment:,.2f} руб.")
        self.loan_sum_label.configure(text=f"Сумма всех платежей: {total:,.2f} руб.")
        self.interest_label.configure(text=f"Начисленные проценты: {interest:,.2f} руб.")
        self.log(f"Рассчитан кредит: сумма={loan}, срок={months} мес., ставка={annual_rate}%")

    def convert(self) -> None:
        target = self.target_var.get()
        if not target:
            messagebox.showwarning("Ошибка ввода", "Выберите валюту для конвертации.")
            return
        try:
            amount = float(self.loan_var.get().replace(",", "."))
        except ValueError:
            messagebox.showwarning("Ошибка ввода", "Введите корректную сумму (поле суммы кредита).")
            return
        if self.is_loan_invalid(amount, "Сумма должна быть больше 0."):
            return

        rate = 0.0
        try:
            rate = db.get_saved_rate(target)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось получить курс: {e}")
            return
        if rate <= 0:
            messagebox.showwarning("Нет данных", "Курс не найден. Обновите курсы валют.")
            return
        # rate хранится как "рублей за единицу валюты"
        result = amount / rate
        self.result_label.configure(text=f"Результат: {amount:,.2f} {BASE_CURRENCY} = {result:,.2f} {target}")
        self.log(f"Конвертация {amount} RUB -> {target} по курсу {rate}")

    def update_db(self) -> None:
        data = api.fetch_rates()
        if not data:
            messagebox.showerror("Ошибка", "Не удалось получить курсы валют.")
            return
        valutes = data.get("Valute", {})
        names = sorted(valutes.keys())
        self.target_entry.configure(values=names)
        if names and not self.target_var.get():
            self.target_var.set(names[0])
        for currency_id, item in valutes.items():
            rate = item.get("Value", 0) / item.get("Nominal", 1)
            db.save_rate(currency_id, item.get("CharCode", currency_id), rate)
        self.log(f"Курсы валют обновлены ({len(valutes)} валют).")


if __name__ == "__main__":
    app = CurrencyConverterApp()
    app.mainloop()
