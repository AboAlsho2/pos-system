"""Sales log tab: every sale in the workbook, with details and deletion."""
import tkinter as tk
from tkinter import messagebox, ttk

from .. import data_store
from ..constants import (
    COLOR_BG,
    COLOR_CARD,
    COLOR_DANGER,
    COLOR_MUTED,
    COLOR_PRIMARY_DARK,
    COLOR_TEXT,
    F_BIG,
    F_BODY,
    F_BODY_BOLD,
    F_SMALL,
    F_SUBTITLE,
)
from ..data_store import build_product_cache, force_backup_excel, safe_save_excel
from ..logging_setup import log_exception
from .styles import card_frame


class SalesLogTabMixin:
    def _build_sales_log_tab(self):
        container = ttk.Frame(self.saleslog_tab)
        container.pack(fill="both", expand=True, padx=4, pady=4)

        card = card_frame(container)
        card.pack(fill="both", expand=True)

        header = tk.Frame(card, bg=COLOR_CARD)
        header.pack(fill="x", padx=16, pady=(14, 6))

        tk.Label(header, text="Sales Log", bg=COLOR_CARD, fg=COLOR_TEXT,
                 font=F_SUBTITLE).pack(side="left")

        ttk.Button(header, text="Clear ALL Sales", style="Danger.TButton",
                   command=self.clear_all_sales).pack(side="right", padx=4)
        ttk.Button(header, text="Delete Selected Sale", style="Danger.TButton",
                   command=self.delete_selected_sale).pack(side="right", padx=4)
        ttk.Button(header, text="Refresh", style="Muted.TButton",
                   command=self.refresh_sales_log).pack(side="right", padx=4)

        tk.Label(card, text="Double-click a sale to see its items.", bg=COLOR_CARD,
                 fg=COLOR_MUTED, font=F_SMALL).pack(anchor="w", padx=16, pady=(0, 6))

        table_frame = tk.Frame(card, bg=COLOR_CARD)
        table_frame.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        self.sales_log_table = ttk.Treeview(
            table_frame, columns=("SaleID", "Date", "Time", "Items", "Total"),
            show="headings", height=18,
        )
        for col, w in [("SaleID", 90), ("Date", 120), ("Time", 110), ("Items", 90), ("Total", 130)]:
            self.sales_log_table.heading(col, text=col)
            self.sales_log_table.column(col, width=w, anchor="center")

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.sales_log_table.yview)
        self.sales_log_table.configure(yscrollcommand=scrollbar.set)
        self.sales_log_table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="left", fill="y")

        self.sales_log_table.bind("<Double-1>", lambda e: self.show_sale_details())

        self._sales_log_cache = {}

    def refresh_sales_log(self):
        if data_store.sales_ws is None:
            return

        for item in self.sales_log_table.get_children():
            self.sales_log_table.delete(item)

        sales = {}

        for row in data_store.sales_ws.iter_rows(min_row=2, values_only=True):
            row = list(row) + [None] * (10 - len(row))

            (
                sale_id,
                date,
                s_time,
                buyer,
                barcode,
                name,
                manufacturer,
                qty,
                price,
                _total
            ) = row[:10]

            if sale_id is None:
                continue  # formatting/totals row, skip

            try:
                sale_id_int = int(sale_id)
                qty = int(qty)
                price = float(price)
            except (TypeError, ValueError):
                continue

            entry = sales.setdefault(
                sale_id_int,
                {
                    "date": date,
                    "time": s_time,
                    "buyer": buyer,
                    "items": [],
                    "total": 0.0
                }
            )

            entry["items"].append(
                {
                    "name": name,
                    "barcode": barcode,
                    "manufacturer": manufacturer,
                    "qty": qty,
                    "price": price
                }
            )

            entry["total"] += qty * price

        self._sales_log_cache = sales

        for sale_id in sorted(sales.keys(), reverse=True):
            data = sales[sale_id]

            self.sales_log_table.insert(
                "",
                "end",
                iid=str(sale_id),
                values=(
                    sale_id,
                    data["date"],
                    data["time"],
                    len(data["items"]),
                    f"{data['total']:.2f}"
                ),
            )

    def show_sale_details(self):
        selected = self.sales_log_table.selection()

        if not selected:
            return

        sale_id = int(selected[0])

        data = self._sales_log_cache.get(sale_id)

        if not data:
            return

        popup = tk.Toplevel(self.root)
        popup.title(f"Sale #{sale_id} Details")
        popup.geometry("440x440")
        popup.configure(bg=COLOR_BG)
        popup.transient(self.root)

        tk.Label(
            popup,
            text=f"Sale #{sale_id}  —  {data['date']} {data['time']}",
            bg=COLOR_BG,
            fg=COLOR_TEXT,
            font=F_SUBTITLE
        ).pack(pady=(14, 4))

        tk.Label(
            popup,
            text=f"Buyer: {data.get('buyer') or 'Not specified'}",
            bg=COLOR_BG,
            fg=COLOR_PRIMARY_DARK,
            font=F_BODY
        ).pack(pady=(0, 10))

        tree = ttk.Treeview(
            popup,
            columns=("Product", "Manufacturer", "Qty", "Price", "Total"),
            show="headings",
            height=10
        )

        for col, w in [
            ("Product", 180),
            ("Manufacturer", 120),
            ("Qty", 60),
            ("Price", 80),
            ("Total", 90)
        ]:
            tree.heading(col, text=col)
            tree.column(col, width=w, anchor="center")

        tree.pack(
            fill="both",
            expand=True,
            padx=16
        )

        for item in data["items"]:
            tree.insert(
                "",
                "end",
                values=(
                    item["name"],
                    item["manufacturer"],
                    item["qty"],
                    f"{item['price']:.2f}",
                    f"{item['qty'] * item['price']:.2f}"
                )
            )

        tk.Label(
            popup,
            text=f"Total: {data['total']:.2f}",
            bg=COLOR_BG,
            fg=COLOR_PRIMARY_DARK,
            font=F_BIG
        ).pack(pady=12)

        ttk.Button(
            popup,
            text="Close",
            style="Muted.TButton",
            command=popup.destroy
        ).pack(pady=(0, 14))

    def delete_selected_sale(self):
        selected = self.sales_log_table.selection()

        if not selected:
            messagebox.showinfo(
                "Delete Sale",
                "Please select a sale to delete."
            )
            return

        sale_id = int(selected[0])

        restore_stock = messagebox.askyesno(
            "Restore Stock?",
            f"Delete Sale #{sale_id} from the Sales sheet.\n\n"
            "Do you also want to add the sold quantities back to product stock?\n\n"
            "(Choosing 'No' will only delete the sale record, stock stays as-is.)",
        )

        if not messagebox.askyesno(
            "Confirm Delete",
            f"This will permanently delete Sale #{sale_id} from the Sales sheet.\n\n"
            "A backup will be created first. This cannot be undone.\n\n"
            "Continue?",
        ):
            return

        rows_to_delete = []
        sold_items = []

        for row_number in range(2, data_store.sales_ws.max_row + 1):

            # Column 1 = Sale ID
            value = data_store.sales_ws.cell(row_number, 1).value

            try:
                if value is not None and int(value) == sale_id:

                    rows_to_delete.append(row_number)

                    # Current Sales columns:
                    # 1 Sale ID
                    # 2 Date
                    # 3 Time
                    # 4 Buyer
                    # 5 Barcode
                    # 6 Product
                    # 7 Manufacturer
                    # 8 Qty
                    # 9 Price
                    # 10 Total

                    barcode_cell = data_store.sales_ws.cell(row_number, 5).value
                    manufacturer_cell = data_store.sales_ws.cell(row_number, 7).value
                    qty_cell = data_store.sales_ws.cell(row_number, 8).value

                    if barcode_cell is not None and qty_cell is not None:
                        sold_items.append(
                            (
                                str(barcode_cell).strip(),
                                manufacturer_cell,
                                qty_cell
                            )
                        )

            except (ValueError, TypeError):
                continue

        if not rows_to_delete:
            messagebox.showerror(
                "Delete Sale",
                "Could not locate this sale's rows."
            )
            return

        start_row = min(rows_to_delete)
        end_row = max(rows_to_delete)
        last_row_to_delete = end_row

        # The colored totals row is appended right after the item rows.
        total_row = end_row + 1

        if (
            total_row <= data_store.sales_ws.max_row
            and data_store.sales_ws.cell(total_row, 1).value is None
        ):
            last_row_to_delete = total_row

        # Create backup before making any changes.
        force_backup_excel(
            label=f"before_delete_sale_{sale_id}"
        )

        try:

            # Restore stock if requested.
            if restore_stock:

                for barcode, manufacturer, qty in sold_items:

                    row_number = data_store.PRODUCT_CACHE.get(barcode)

                    if row_number is not None:

                        try:
                            current_stock = int(
                                data_store.ws.cell(row_number, 4).value
                            )

                            data_store.ws.cell(row_number, 4).value = (
                                current_stock + int(qty)
                            )

                        except (ValueError, TypeError):
                            pass

            # Delete sale item rows + colored total row.
            data_store.sales_ws.delete_rows(
                start_row,
                last_row_to_delete - start_row + 1
            )

            if not safe_save_excel():
                raise PermissionError(
                    "Could not save Excel file. "
                    "Make sure it is not open in Excel or another program."
                )

        except Exception as e:

            log_exception("Delete sale failed")

            messagebox.showerror(
                "Delete Failed",
                str(e)
            )

            return

        build_product_cache()

        self.refresh_sales_log()
        self.refresh_reports()
        self.refresh_products_table()

        self.set_status(
            f"Sale #{sale_id} deleted."
        )

        messagebox.showinfo(
            "Delete Sale",
            f"Sale #{sale_id} has been deleted."
        )

    def clear_all_sales(self):
        if data_store.sales_ws.max_row <= 1:
            messagebox.showinfo("Clear Sales", "The Sales sheet is already empty.")
            return

        confirm_win = tk.Toplevel(self.root)
        confirm_win.title("Clear ALL Sales")
        confirm_win.geometry("440x240")
        confirm_win.configure(bg=COLOR_BG)
        confirm_win.transient(self.root)
        confirm_win.grab_set()

        tk.Label(confirm_win, text="⚠ This will permanently delete ALL sales history.",
                 bg=COLOR_BG, fg=COLOR_DANGER, font=F_BODY_BOLD,
                 wraplength=400, justify="left").pack(padx=16, pady=(16, 6))

        tk.Label(
            confirm_win,
            text="Product stock will NOT be changed. A backup of the current file "
                 "will be created first.\n\nType DELETE below to confirm:",
            bg=COLOR_BG, fg=COLOR_TEXT, font=F_SMALL, wraplength=400, justify="left",
        ).pack(padx=16, pady=(0, 10))

        confirm_var = tk.StringVar()
        entry = tk.Entry(confirm_win, textvariable=confirm_var, font=F_BODY, relief="solid", bd=1)
        entry.pack(padx=16, fill="x", ipady=5)
        entry.focus()

        def do_clear():
            if confirm_var.get().strip().upper() != "DELETE":
                messagebox.showerror("Clear Sales", "Please type DELETE exactly to confirm.", parent=confirm_win)
                return

            force_backup_excel(label="before_clear_all_sales")

            try:
                if data_store.sales_ws.max_row > 1:
                    data_store.sales_ws.delete_rows(2, data_store.sales_ws.max_row - 1)
                if not safe_save_excel():
                    raise PermissionError(
                        "Could not save Excel file. Make sure it is not open in Excel or another program."
                    )
            except Exception as e:
                log_exception("Clear all sales failed")
                messagebox.showerror("Clear Sales Failed", str(e), parent=confirm_win)
                return

            confirm_win.destroy()
            self.refresh_sales_log()
            self.refresh_reports()
            self.set_status("All sales history cleared.")
            messagebox.showinfo("Clear Sales", "All sales history has been cleared.")

        buttons = tk.Frame(confirm_win, bg=COLOR_BG)
        buttons.pack(pady=14)
        ttk.Button(buttons, text="Clear Everything", style="Danger.TButton", command=do_clear).pack(side="left", padx=8)
        ttk.Button(buttons, text="Cancel", style="Muted.TButton", command=confirm_win.destroy).pack(side="left", padx=8)
