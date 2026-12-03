import sys
import types
import unittest
from unittest.mock import MagicMock, patch

# Заглушки tkinter: CI-окружение не имеет графической библиотеки
_tk = types.ModuleType("tkinter")


class _Dummy:
    def __init__(self, *args, **kwargs):
        pass


class _Tk(_Dummy):
    pass


class _StringVar(_Dummy):
    def __init__(self, value=""):
        self._value = str(value)

    def get(self):
        return self._value

    def set(self, value):
        self._value = str(value)


_tk.Tk = _Tk
_tk.StringVar = _StringVar
_tk.Text = _Dummy
_ttk = types.ModuleType("tkinter.ttk")
for _name in ("Label", "Entry", "Button", "Combobox", "Separator"):
    setattr(_ttk, _name, _Dummy)
_messagebox = types.ModuleType("tkinter.messagebox")
for _name in ("showinfo", "showwarning", "showerror", "askyesno"):
    setattr(_messagebox, _name, lambda *a, **k: None)
sys.modules["tkinter"] = _tk
sys.modules["tkinter.ttk"] = _ttk
sys.modules["tkinter.messagebox"] = _messagebox

import db
import main


def make_app(loan="120000", months="12", rate="12", target="USD"):
    app = main.CurrencyConverterApp.__new__(main.CurrencyConverterApp)
    app.loan_var = _tk.StringVar(loan)
    app.loan_time_var = _tk.StringVar(months)
    app.annual_interest_var = _tk.StringVar(rate)
    app.base_var = _tk.StringVar("RUB")
    app.target_var = _tk.StringVar(target)
    app.monthly_label = MagicMock()
    app.loan_sum_label = MagicMock()
    app.interest_label = MagicMock()
    app.result_label = MagicMock()
    app.target_entry = MagicMock()
    app.log_text = MagicMock()
    return app


class TestCalculateLoan(unittest.TestCase):
    def test_calculate_loan_success(self):
        app = make_app(loan="120000", months="12", rate="12")
        app.calculate_loan()
        text = app.monthly_label.configure.call_args.kwargs["text"]
        # аннуитет: 120000 * 0.01 * 1.01^12 / (1.01^12 - 1) = 10661.89 руб.
        self.assertIn("10,661.85", text)

    def test_calculate_loan_invalid_loan_amount(self):
        app = make_app(loan="0")
        with patch.object(main, "messagebox") as mb:
            app.calculate_loan()
        mb.showwarning.assert_called()


class TestConvert(unittest.TestCase):
    def test_convert_success(self):
        app = make_app(loan="900", target="USD")
        with patch.object(main.db, "get_saved_rate", return_value=90.0):
            app.convert()
        text = app.result_label.configure.call_args.kwargs["text"]
        self.assertIn("10.00 USD", text)

    def test_convert_none_rate(self):
        app = make_app(loan="900", target="USD")
        with patch.object(main.db, "get_saved_rate", return_value=0.0):
            with patch.object(main, "messagebox") as mb:
                app.convert()
        mb.showwarning.assert_called()
        app.result_label.configure.assert_not_called()

    def test_convert_exception(self):
        app = make_app(loan="900", target="USD")
        with patch.object(main.db, "get_saved_rate", side_effect=Exception("db down")):
            with patch.object(main, "messagebox") as mb:
                app.convert()
        mb.showerror.assert_called()


class TestUpdateDb(unittest.TestCase):
    def test_update_db_success(self):
        app = make_app(target="")
        data = {"Valute": {"USD": {"CharCode": "USD", "Value": 90.5, "Nominal": 1}}}
        with patch.object(main.api, "fetch_rates", return_value=data), \
                patch.object(main.db, "save_rate") as save_rate:
            app.update_db()
        save_rate.assert_called_once()
        app.target_entry.configure.assert_called()

    def test_update_db_empty_rates(self):
        app = make_app(target="")
        with patch.object(main.api, "fetch_rates", return_value={"Valute": {}}), \
                patch.object(main.db, "save_rate") as save_rate:
            app.update_db()
        save_rate.assert_not_called()


if __name__ == "__main__":
    unittest.main()
