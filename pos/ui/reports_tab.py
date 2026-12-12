"""Reports tab: daily sales, top products, sales by manufacturer, Excel export."""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

from .. import data_store
from ..constants import (
    COLOR_CARD,
    COLOR_TEXT,
    F_SUBTITLE,
)
from ..logging_setup import log_exception
from .styles import card_frame


class ReportsTabMixin:
    def _build_reports_tab(self):
        container = ttk.Frame(self.reports_tab)
        container.pack(fill="both", expand=True, padx=4, pady=4)

        # =========================================================
        # TOP SECTION
        # =========================================================

        top = ttk.Frame(container)
        top.pack(fill="both", expand=True)

        # ---------------------------------------------------------
        # Daily Sales
        # ---------------------------------------------------------

        left = card_frame(top)
        left.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(0, 8)
        )

        header1 = tk.Frame(left, bg=COLOR_CARD)
        header1.pack(
            fill="x",
            padx=16,
            pady=(14, 6)
        )

        tk.Label(
            header1,
            text="Daily Sales Summary",
            bg=COLOR_CARD,
            fg=COLOR_TEXT,
            font=F_SUBTITLE
        ).pack(side="left")

        ttk.Button(
            header1,
            text="Refresh",
            style="Muted.TButton",
            command=self.refresh_reports
        ).pack(side="right")

        self.daily_table = ttk.Treeview(
            left,
            columns=("Date", "Sales", "Revenue"),
            show="headings",
            height=10
        )

        for col, w in [
            ("Date", 140),
            ("Sales", 100),
            ("Revenue", 140)
        ]:
            self.daily_table.heading(
                col,
                text=col
            )
            self.daily_table.column(
                col,
                width=w,
                anchor="center"
            )

        self.daily_table.pack(
            fill="both",
            expand=True,
            padx=16,
            pady=(0, 16)
        )

        # ---------------------------------------------------------
        # Top Products
        # ---------------------------------------------------------

        right = card_frame(top)
        right.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(8, 0)
        )

        header2 = tk.Frame(right, bg=COLOR_CARD)
        header2.pack(
            fill="x",
            padx=16,
            pady=(14, 6)
        )

        tk.Label(
            header2,
            text="Top Products (by quantity sold)",
            bg=COLOR_CARD,
            fg=COLOR_TEXT,
            font=F_SUBTITLE
        ).pack(side="left")

        self.top_products_table = ttk.Treeview(
            right,
            columns=("Product", "Qty Sold", "Revenue"),
            show="headings",
            height=10
        )

        for col, w in [
            ("Product", 220),
            ("Qty Sold", 100),
            ("Revenue", 140)
        ]:
            self.top_products_table.heading(
                col,
                text=col
            )
            self.top_products_table.column(
                col,
                width=w,
                anchor="center"
            )

        self.top_products_table.pack(
            fill="both",
            expand=True,
            padx=16,
            pady=(0, 16)
        )

        # =========================================================
        # BOTTOM SECTION - MANUFACTURER REPORT
        # =========================================================

        manufacturer_card = card_frame(container)
        manufacturer_card.pack(
            fill="both",
            expand=True,
            pady=(8, 0)
        )

        header3 = tk.Frame(manufacturer_card, bg=COLOR_CARD)
        header3.pack(fill="x", padx=16, pady=(14, 6))

        tk.Label(
            header3,
            text="Sales by Manufacturer",
            font=("Segoe UI", 14, "bold"),
            bg=COLOR_CARD,
            fg=COLOR_TEXT
        ).pack(side="left")

        ttk.Button(
            header3,
            text="View Details",
            style="Primary.TButton",
            command=self.view_manufacturer_details
        ).pack(side="right")

        self.manufacturer_table = ttk.Treeview(
            manufacturer_card,
            columns=(
                "Manufacturer",
                "Qty Sold",
                "Revenue"
            ),
            show="headings",
            height=8
        )

        for col, w in [
            ("Manufacturer", 260),
            ("Qty Sold", 120),
            ("Revenue", 160)
        ]:
            self.manufacturer_table.heading(
                col,
                text=col
            )

            self.manufacturer_table.column(
                col,
                width=w,
                anchor="center"
            )

        self.manufacturer_table.pack(
            fill="both",
            expand=True,
            padx=16,
            pady=(0, 16)
        )

    def view_manufacturer_details(self):
        selected = self.manufacturer_table.selection()

        if not selected:
            messagebox.showinfo(
                "Manufacturer Details",
                "Please select a manufacturer first."
            )
            return

        item = self.manufacturer_table.item(selected[0])
        manufacturer = str(item["values"][0]).strip()

        details = {}

        for row in data_store.sales_ws.iter_rows(min_row=2, values_only=True):
            row = list(row) + [None] * (10 - len(row))

            (
                sale_id,
                date,
                sale_time,
                buyer,
                barcode,
                product_name,
                row_manufacturer,
                qty,
                price,
                total
            ) = row[:10]

            if sale_id is None:
                continue

            row_manufacturer = str(row_manufacturer or "").strip()

            if row_manufacturer != manufacturer:
                continue

            product_name = str(product_name or barcode or "").strip()

            try:
                qty = int(qty)
                price = float(price)
            except (TypeError, ValueError):
                continue

            if product_name not in details:
                details[product_name] = {
                    "qty": 0,
                    "revenue": 0.0
                }

            details[product_name]["qty"] += qty
            details[product_name]["revenue"] += qty * price

        # Create details window
        window = tk.Toplevel(self.root)
        window.title(f"Manufacturer Details - {manufacturer}")
        window.geometry("650x500")
        window.transient(self.root)
        window.grab_set()

        # Header
        header = tk.Frame(window, bg=COLOR_CARD)
        header.pack(fill="x", padx=12, pady=12)

        tk.Label(
            header,
            text=manufacturer,
            font=("Segoe UI", 16, "bold"),
            bg=COLOR_CARD,
            fg=COLOR_TEXT
        ).pack(side="left")

        # Table
        table_frame = tk.Frame(window, bg=COLOR_CARD)
        table_frame.pack(fill="both", expand=True, padx=12, pady=(0, 8))

        table = ttk.Treeview(
            table_frame,
            columns=("Product", "Qty", "Revenue"),
            show="headings"
        )

        table.heading("Product", text="Product")
        table.heading("Qty", text="Qty Sold")
        table.heading("Revenue", text="Revenue")

        table.column("Product", width=330, anchor="w")
        table.column("Qty", width=100, anchor="center")
        table.column("Revenue", width=140, anchor="center")

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=table.yview
        )

        table.configure(yscrollcommand=scrollbar.set)

        table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        total_qty = 0
        total_revenue = 0.0

        for product_name, data in sorted(details.items()):
            table.insert(
                "",
                "end",
                values=(
                    product_name,
                    data["qty"],
                    f"{data['revenue']:.2f}"
                )
            )

            total_qty += data["qty"]
            total_revenue += data["revenue"]

        # Total
        total_frame = tk.Frame(window, bg=COLOR_CARD)
        total_frame.pack(fill="x", padx=12, pady=8)

        tk.Label(
            total_frame,
            text=f"Total Qty: {total_qty}",
            font=("Segoe UI", 11, "bold"),
            bg=COLOR_CARD,
            fg=COLOR_TEXT
        ).pack(side="left")

        tk.Label(
            total_frame,
            text=f"Total Revenue: {total_revenue:.2f}",
            font=("Segoe UI", 11, "bold"),
            bg=COLOR_CARD,
            fg=COLOR_TEXT
        ).pack(side="right")

        # Buttons
        buttons = tk.Frame(window, bg=COLOR_CARD)
        buttons.pack(fill="x", padx=12, pady=(4, 12))

        ttk.Button(
            buttons,
            text="Export Excel",
            style="Primary.TButton",
            command=lambda: self.export_manufacturer_excel(
                manufacturer,
                details,
                total_qty,
                total_revenue
            )
        ).pack(side="left", padx=4)


        ttk.Button(
            buttons,
            text="Close",
            command=window.destroy
        ).pack(side="right", padx=4)

    def export_manufacturer_excel(
        self,
        manufacturer,
        details,
        total_qty,
        total_revenue
    ):
        file_path = filedialog.asksaveasfilename(
            title="تقرير بيع محاربين",
            defaultextension=".xlsx",
            filetypes=[
                ("Excel Workbook", "*.xlsx"),
                ("All Files", "*.*"),
            ],
            initialfile=f"{manufacturer}.xlsx"
        )

        if not file_path:
            return

        try:
            export_wb = openpyxl.Workbook()
            export_ws = export_wb.active
            export_ws.title = "تقرير بيع محاربين"

            # Title
            export_ws["A1"] = "تقرير بيع محاربين"
            export_ws["A2"] = "المصنّع"
            export_ws["B2"] = manufacturer

            # Headers
            headers = ["المنتج", "الكمية المباعة", "الإيرادات"]

            for col, header in enumerate(headers, start=1):
                export_ws.cell(
                    row=4,
                    column=col,
                    value=header
                )

            # Product data
            row_number = 5

            for product_name, data in sorted(details.items()):
                export_ws.cell(
                    row=row_number,
                    column=1,
                    value=product_name
                )

                export_ws.cell(
                    row=row_number,
                    column=2,
                    value=data["qty"]
                )

                export_ws.cell(
                    row=row_number,
                    column=3,
                    value=data["revenue"]
                )

                row_number += 1

            # Total
            export_ws.cell(
                row=row_number + 1,
                column=1,
                value="TOTAL"
            )

            export_ws.cell(
                row=row_number + 1,
                column=2,
                value=total_qty
            )

            export_ws.cell(
                row=row_number + 1,
                column=3,
                value=total_revenue
            )

            # Formatting
            title_font = Font(
                size=16,
                bold=True
            )

            header_font = Font(
                bold=True,
                color="FFFFFF"
            )

            total_font = Font(
                bold=True
            )

            header_fill = PatternFill(
                "solid",
                fgColor="4472C4"
            )

            total_fill = PatternFill(
                "solid",
                fgColor="D9EAF7"
            )

            export_ws["A1"].font = title_font

            for cell in export_ws[4]:
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(
                    horizontal="center"
                )

            total_row = row_number + 1

            for cell in export_ws[total_row]:
                cell.font = total_font
                cell.fill = total_fill

            # Number formatting
            for row in range(5, row_number):
                export_ws.cell(
                    row=row,
                    column=3
                ).number_format = "#,##0.00"

            export_ws.cell(
                row=total_row,
                column=3
            ).number_format = "#,##0.00"

            # Alignment
            for row in export_ws.iter_rows(
                min_row=4,
                max_row=total_row
            ):
                row[1].alignment = Alignment(
                    horizontal="center"
                )

                row[2].alignment = Alignment(
                    horizontal="center"
                )

            # Column widths
            export_ws.column_dimensions["A"].width = 40
            export_ws.column_dimensions["B"].width = 15
            export_ws.column_dimensions["C"].width = 18

            # Freeze header
            export_ws.freeze_panes = "A5"

            export_wb.save(file_path)

            messagebox.showinfo(
                "Export Complete",
                f"Report exported successfully.\n\n{file_path}"
            )

        except Exception:
            log_exception("Failed to export manufacturer report")
            messagebox.showerror(
                "Export Error",
                "Failed to export the Excel report."
            )

    def refresh_reports(self):
        if data_store.sales_ws is None:
            return

        # Clear existing report tables
        for t in (
            self.daily_table,
            self.top_products_table,
            self.manufacturer_table,

        ):
            for item in t.get_children():
                t.delete(item)

        daily_totals = {}
        product_totals = {}
        manufacturer_totals = {}

        for row in data_store.sales_ws.iter_rows(min_row=2, values_only=True):



            row = list(row) + [None] * (10 - len(row))

            (
                sale_id,
                date,
                sale_time,
                buyer,
                barcode,
                product_name,
                manufacturer,
                qty,
                price,
                total
            ) = row[:10]

            # Formatting / total row
            if sale_id is None:
                continue

            try:
                sale_id = int(sale_id)
                qty = int(qty)
                price = float(price)
            except (TypeError, ValueError):
                continue

            item_total = qty * price

            # -----------------------------
            # Daily Sales
            # -----------------------------
            daily_totals.setdefault(
                date,
                {
                    "sales": set(),
                    "revenue": 0.0
                }
            )

            daily_totals[date]["sales"].add(sale_id)
            daily_totals[date]["revenue"] += item_total

            # -----------------------------
            # Top Products
            # -----------------------------
            key = product_name or barcode

            product_totals.setdefault(
                key,
                {
                    "qty": 0,
                    "revenue": 0.0
                }
            )

            product_totals[key]["qty"] += qty
            product_totals[key]["revenue"] += item_total
            # -----------------------------
            # Sales by Manufacturer
            # -----------------------------
            manufacturer_key = manufacturer or "Unknown"

            manufacturer_totals.setdefault(
                manufacturer_key,
                {
                    "qty": 0,
                    "revenue": 0.0
                }
            )

            manufacturer_totals[manufacturer_key]["qty"] += qty
            manufacturer_totals[manufacturer_key]["revenue"] += item_total

        # -----------------------------
        # Daily Sales Table
        # -----------------------------
        for date in sorted(
            daily_totals.keys(),
            reverse=True
        )[:60]:

            data = daily_totals[date]

            self.daily_table.insert(
                "",
                "end",
                values=(
                    date,
                    len(data["sales"]),
                    f"{data['revenue']:.2f}"
                ),
            )

        # -----------------------------
        # Top Products Table
        # -----------------------------
        top_products = sorted(
            product_totals.items(),
            key=lambda kv: kv[1]["qty"],
            reverse=True
        )[:30]

        for name, data in top_products:

            self.top_products_table.insert(
                "",
                "end",
                values=(
                    name,
                    data["qty"],
                    f"{data['revenue']:.2f}"
                )
            )

        # -----------------------------
        # Manufacturer Report
        # -----------------------------
        top_manufacturers = sorted(
            manufacturer_totals.items(),
            key=lambda kv: kv[1]["qty"],
            reverse=True
        )[:30]

        for manufacturer_name, data in top_manufacturers:

            self.manufacturer_table.insert(
                "",
                "end",
                values=(
                    manufacturer_name,
                    data["qty"],
                    f"{data['revenue']:.2f}"
                )
            )

        self.manufacturer_table.bind(
        "<Double-1>",
        lambda e: self.view_manufacturer_details()
)
