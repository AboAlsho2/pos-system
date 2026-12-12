"""Sales tab: scan or type a barcode, edit the cart, complete the sale."""
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

from .. import config, data_store, session
from ..constants import (
    COLOR_BG,
    COLOR_CARD,
    COLOR_DANGER,
    COLOR_MUTED,
    COLOR_PRIMARY_DARK,
    COLOR_SUCCESS_DARK,
    COLOR_TEXT,
    FONT_FAMILY,
    F_BIG,
    F_BODY,
    F_BODY_BOLD,
    F_SMALL,
    F_SUBTITLE,
    F_TITLE,
    PAPER_SIZES,
)
from ..data_store import (
    find_product,
    format_sale_in_excel,
    get_all_buyers,
    get_buyer_phone,
    get_next_sale_id,
    reload_from_disk,
    safe_save_excel,
    set_buyer_phone,
)
from ..logging_setup import log_exception
from ..printing import print_receipt
from ..receipt import generate_receipt
from .styles import card_frame


class SalesTabMixin:
    def _build_sales_tab(self):
        container = ttk.Frame(self.sales_tab)
        container.pack(fill="both", expand=True, padx=4, pady=4)

        left = tk.Frame(container, bg=COLOR_BG, width=340)
        left.pack(side="left", fill="y", padx=(0, 12))
        left.pack_propagate(False)

        right = tk.Frame(container, bg=COLOR_BG)
        right.pack(side="left", fill="both", expand=True)

        # ---------- Current product card ----------
        product_card = card_frame(left)
        product_card.pack(fill="x", pady=(0, 12))

        tk.Label(product_card, text="Scanned Product", bg=COLOR_CARD, fg=COLOR_MUTED,
                 font=F_SMALL).pack(anchor="w", padx=16, pady=(14, 2))

        self.barcode_value = tk.Label(product_card, text="Barcode: -", bg=COLOR_CARD,
                                       fg=COLOR_TEXT, font=F_BODY)
        self.barcode_value.pack(anchor="w", padx=16)

        self.name_value = tk.Label(product_card, text="Product: -", bg=COLOR_CARD,
                                    fg=COLOR_TEXT, font=F_BIG, wraplength=290, justify="left")
        self.name_value.pack(anchor="w", padx=16, pady=(4, 4))


        self.manufacturer_value = tk.Label(product_card,text="Manufacturer: -",bg=COLOR_CARD,fg=COLOR_MUTED,font=F_BODY)
        self.manufacturer_value.pack(anchor="w", padx=16, pady=(0, 4))

        self.price_value = tk.Label(product_card, text="Price: -", bg=COLOR_CARD,
                                     fg=COLOR_PRIMARY_DARK, font=F_BODY_BOLD)
        self.price_value.pack(anchor="w", padx=16)

        self.stock_value = tk.Label(product_card, text="Stock: -", bg=COLOR_CARD,
                                     fg=COLOR_MUTED, font=F_BODY)
        self.stock_value.pack(anchor="w", padx=16, pady=(0, 16))

        # ---------- Manual barcode entry ----------
        manual_card = card_frame(left)
        manual_card.pack(fill="x", pady=(0, 12))

        tk.Label(manual_card, text="Manual Barcode / Search", bg=COLOR_CARD, fg=COLOR_MUTED,
                 font=F_SMALL).pack(anchor="w", padx=16, pady=(14, 6))

        entry_row = tk.Frame(manual_card, bg=COLOR_CARD)
        entry_row.pack(fill="x", padx=16, pady=(0, 16))

        self.manual_entry = ttk.Entry(entry_row, font=F_BODY)
        self.manual_entry.pack(side="left", fill="x", expand=True, ipady=4)
        self.manual_entry.bind("<Return>", lambda e: self.manual_search())

        ttk.Button(entry_row, text="Add", style="Primary.TButton",
                   command=self.manual_search).pack(side="left", padx=(8, 0))

        # ---------- Cart card ----------
        cart_card = card_frame(right)
        cart_card.pack(fill="both", expand=True)

        cart_header = tk.Frame(cart_card, bg=COLOR_CARD)
        cart_header.pack(fill="x", padx=16, pady=(14, 6))

        tk.Label(cart_header, text="Cart", bg=COLOR_CARD, fg=COLOR_TEXT,
                 font=F_SUBTITLE).pack(side="left")

        ttk.Button(cart_header, text="Remove Selected", style="Muted.TButton",
                   command=self.remove_selected).pack(side="right", padx=4)
        ttk.Button(cart_header, text="Clear Cart", style="Danger.TButton",
                   command=self.clear_cart).pack(side="right", padx=4)

        table_frame = tk.Frame(cart_card, bg=COLOR_CARD)
        table_frame.pack(fill="both", expand=True, padx=16)

        self.cart_table = ttk.Treeview(
            table_frame, columns=("Product", "Manufacturer", "Qty", "Price", "Total"),
            show="headings", height=14,
        )
        for col, w, anchor in [("Product", 250, "w"), ("Manufacturer", 200, "w"), ("Qty", 80, "center"),
                                ("Price", 110, "center"), ("Total", 130, "center")]:
            self.cart_table.heading(col, text=col)
            self.cart_table.column(col, width=w, anchor=anchor)

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.cart_table.yview)
        self.cart_table.configure(yscrollcommand=scrollbar.set)
        self.cart_table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="left", fill="y")

        self.cart_table.bind("<Double-1>", self.edit_cart_quantity)

        # ---------- Totals / complete sale ----------
        bottom = tk.Frame(cart_card, bg=COLOR_CARD)
        bottom.pack(fill="x", padx=16, pady=16)

        totals_frame = tk.Frame(bottom, bg=COLOR_CARD)
        totals_frame.pack(side="left")
        tk.Label(totals_frame, text="TOTAL", bg=COLOR_CARD, fg=COLOR_MUTED,
                 font=F_SMALL).pack(anchor="w")
        self.total_value = tk.Label(totals_frame, text="0.00", bg=COLOR_CARD,
                                     fg=COLOR_PRIMARY_DARK, font=(FONT_FAMILY, 24, "bold"))
        self.total_value.pack(anchor="w")

        ttk.Button(bottom, text="✓  COMPLETE SALE", style="Success.TButton",
                   command=self.complete_sale).pack(side="right", ipadx=10, ipady=4)

    def manual_search(self):
        barcode = self.manual_entry.get().strip()
        if not barcode:
            return
        self.manual_entry.delete(0, tk.END)
        self.process_scanned_barcode(barcode)

    def process_scanned_barcode(self, barcode):

        self.barcode_value.config(text=f"Barcode: {barcode}")
        product = find_product(barcode)

        if product is None:
            session.current_product = None
            self.name_value.config(text="Product: -")
            self.price_value.config(text="Price: -")
            self.manufacturer_value.config(text="Manufacturer: -")
            self.stock_value.config(text="Stock: -")
            self.set_status("Product NOT Found!")
            return

        session.current_product = product
        self.name_value.config(text=f"Product: {product['name']}")
        self.manufacturer_value.config(text=f"Manufacturer: {product['manufacturer']}")
        self.price_value.config(text=f"Price: {product['price']:.2f}")

        stock_text = f"Stock: {product['stock']}"
        if product["stock"] <= config.LOW_STOCK_THRESHOLD:
            stock_text += "  ⚠ Low stock"
            self.stock_value.config(text=stock_text, fg=COLOR_DANGER)
        else:
            self.stock_value.config(text=stock_text, fg=COLOR_MUTED)

        self.add_to_cart()

    def add_to_cart(self):

        if session.current_product is None:
            return

        barcode = session.current_product["barcode"]
        product = find_product(barcode)

        if product is None:
            session.current_product = None
            self.set_status("Product is no longer available.")
            return

        current_cart_quantity = session.cart.get(barcode, {}).get("qty", 0)

        if current_cart_quantity >= product["stock"]:
            self.set_status("Not enough stock.")
            return

        if barcode in session.cart:
            session.cart[barcode]["qty"] += 1
        else:
            session.cart[barcode] = {"name": product["name"],"manufacturer": product["manufacturer"], "price": product["price"], "qty": 1}

        self.update_cart()
        self.set_status(f"Added: {product['name']}")

    def update_cart(self):
        for item in self.cart_table.get_children():
            self.cart_table.delete(item)

        total = 0
        for barcode, item in session.cart.items():
            quantity = item["qty"]
            price = item["price"]
            item_total = quantity * price
            total += item_total

            self.cart_table.insert(
                "", "end", iid=barcode,
                values=(item["name"], item["manufacturer"], quantity, f"{price:.2f}", f"{item_total:.2f}"),
            )

        self.total_value.config(text=f"{total:.2f}")

    def remove_selected(self):
        selected = self.cart_table.selection()
        if not selected:
            self.set_status("Select an item first.")
            return
        for item_id in selected:
            if item_id in session.cart:
                del session.cart[item_id]
        self.update_cart()
        self.set_status("Item removed.")

    def clear_cart(self):
        if not session.cart:
            self.set_status("Cart is already empty.")
            return
        if not messagebox.askyesno("Clear Cart", "Are you sure you want to clear the cart?"):
            return
        session.cart.clear()
        self.update_cart()
        self.set_status("Cart cleared.")

    def edit_cart_quantity(self, event):
        item_id = self.cart_table.identify_row(event.y)
        column = self.cart_table.identify_column(event.x)

        if not item_id or column != "#3":
            return

        bbox = self.cart_table.bbox(item_id, column)
        if not bbox:
            return
        x, y, width, height = bbox

        current_value = self.cart_table.set(item_id, "Qty")

        edit_entry = tk.Entry(self.cart_table, font=F_BODY, justify="center")
        edit_entry.place(x=x, y=y, width=width, height=height)
        edit_entry.insert(0, current_value)
        edit_entry.select_range(0, tk.END)
        edit_entry.focus()

        def save_quantity(event=None):
            try:
                new_quantity = int(edit_entry.get().strip())
            except ValueError:
                messagebox.showerror("Invalid Quantity", "Quantity must be a whole number.")
                edit_entry.focus()
                return

            if new_quantity < 1:
                messagebox.showerror("Invalid Quantity", "Quantity must be at least 1.")
                edit_entry.focus()
                return

            product = find_product(item_id)
            if product is None:
                edit_entry.destroy()
                if item_id in session.cart:
                    del session.cart[item_id]
                self.update_cart()
                return

            if new_quantity > product["stock"]:
                messagebox.showerror("Not Enough Stock", f"Available stock: {product['stock']}")
                edit_entry.focus()
                return

            session.cart[item_id]["qty"] = new_quantity
            edit_entry.destroy()
            self.update_cart()

        edit_entry.bind("<Return>", save_quantity)
        edit_entry.bind("<Escape>", lambda e: edit_entry.destroy())

    def ask_for_buyer(self):
        buyers = get_all_buyers()

        dialog = tk.Toplevel(self.root)
        dialog.title("Buyer")
        dialog.geometry("500x480")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()

        result = {"buyer": None, "phone": ""}

        title = tk.Label(
            dialog,
            text="Select Buyer",
            font=F_TITLE,
            fg=COLOR_TEXT,
        )
        title.pack(pady=(20, 5))

        subtitle = tk.Label(
            dialog,
            text="Choose an existing buyer or type a new one.",
            font=F_BODY,
            fg=COLOR_MUTED,
        )
        subtitle.pack(pady=(0, 15))

        entry = ttk.Entry(dialog, font=F_BODY)
        entry.pack(fill="x", padx=40)

        listbox = tk.Listbox(
            dialog,
            font=F_BODY,
            height=6,
        )
        listbox.pack(fill="x", padx=40, pady=(5, 10))

        tk.Label(
            dialog,
            text="رقم التليفون",
            font=F_BODY_BOLD,
            fg=COLOR_TEXT,
        ).pack(anchor="w", padx=40)

        phone_entry = ttk.Entry(dialog, font=F_BODY)
        phone_entry.pack(fill="x", padx=40, pady=(2, 10))

        def refresh_list(event=None):
            query = entry.get().strip().lower()

            listbox.delete(0, tk.END)

            for buyer in buyers:
                if not query or query in buyer.lower():
                    listbox.insert(tk.END, buyer)

        def select_buyer(event=None):
            selection = listbox.curselection()

            if not selection:
                return

            buyer = listbox.get(selection[0])

            entry.delete(0, tk.END)
            entry.insert(0, buyer)

            phone_entry.delete(0, tk.END)
            phone_entry.insert(0, get_buyer_phone(buyer))

        def confirm():
            buyer = entry.get().strip()

            if not buyer:
                messagebox.showwarning(
                    "Buyer Required",
                    "Please enter or select a buyer.",
                    parent=dialog,
                )
                return

            result["buyer"] = buyer
            result["phone"] = phone_entry.get().strip()
            dialog.destroy()

        listbox.bind("<Double-Button-1>", select_buyer)

        entry.bind("<KeyRelease>", refresh_list)

        buttons = tk.Frame(dialog)
        buttons.pack(pady=(0, 15))

        ttk.Button(
            buttons,
            text="Continue",
            command=confirm,
        ).pack(side="left", padx=5)

        ttk.Button(
            buttons,
            text="Cancel",
            command=dialog.destroy,
        ).pack(side="left", padx=5)

        refresh_list()

        entry.focus_set()

        self.root.wait_window(dialog)

        if result["buyer"] is None:
            return None
        return result["buyer"], result["phone"]

    def complete_sale(self):
        self.scan_paused = True
        try:
            self._complete_sale_inner()
        finally:
            self.scan_paused = False

    def _complete_sale_inner(self):

        if not session.cart:
            messagebox.showwarning("Empty Cart", "There are no products in the cart.")
            return

        products_to_update = []
        for barcode, item in session.cart.items():
            product = find_product(barcode)

            if product is None:
                messagebox.showerror("Sale Error", f"Product '{barcode}' was not found in Excel.")
                return
            if item["qty"] <= 0:
                messagebox.showerror("Quantity Error", f"Invalid quantity for {item['name']}.")
                return
            if item["qty"] > product["stock"]:
                messagebox.showerror(
                    "Not Enough Stock",
                    f"{item['name']}\n\nAvailable: {product['stock']}\nRequested: {item['qty']}",
                )
                return

            products_to_update.append((barcode, item, product))

        total = sum(
            item["qty"] * item["price"]
            for _, item, _ in products_to_update
        )

        buyer_result = self.ask_for_buyer()

        if buyer_result is None:
            return

        buyer, phone = buyer_result

        session.current_sale_buyer = buyer
        session.current_sale_phone = phone

        existing_buyers = get_all_buyers()

        if buyer not in existing_buyers:
            add_new_buyer = messagebox.askyesno(
                "New Buyer",
                f'"{buyer}" is not registered.\n\n'
                "Do you want to add this buyer and continue the sale?"
            )

            if not add_new_buyer:
                return

            data_store.buyers_ws.append([buyer, phone])
        elif phone and phone != get_buyer_phone(buyer):
            set_buyer_phone(buyer, phone)

        sale_id = get_next_sale_id()
        now = datetime.now()
        sale_date = now.strftime("%Y-%m-%d")
        sale_time = now.strftime("%H:%M:%S")

        session.current_sale_items = [
            {
                "name": item["name"],
                "manufacturer": product["manufacturer"],
                "qty": item["qty"],
                "price": item["price"],
            }
            for _, item, product in products_to_update
        ]

        session.current_sale_date = sale_date
        session.current_sale_time = sale_time

        start_row = data_store.sales_ws.max_row + 1

        try:
            for barcode, item, product in products_to_update:
                item_total = item["qty"] * item["price"]
                data_store.sales_ws.append(
                    [sale_id, sale_date, sale_time,buyer, barcode, item["name"], product["manufacturer"],
                     item["qty"], item["price"], item_total]
                )

            for barcode, item, product in products_to_update:
                row_number = product["row"]
                current_stock = int(data_store.ws.cell(row_number, 4).value)
                new_stock = current_stock - item["qty"]
                if new_stock < 0:
                    raise ValueError("Stock cannot become negative.")
                data_store.ws.cell(row_number, 4).value = new_stock

            end_row = data_store.sales_ws.max_row
            format_sale_in_excel(start_row, end_row, sale_id, total)

            if not safe_save_excel():
                raise PermissionError("Could not save Excel file.")

        except Exception as e:
            log_exception("Sale failed")
            try:
                reload_from_disk()
            except Exception:
                log_exception("Rollback reload failed")
            messagebox.showerror("Sale Failed", f"The sale could not be completed.\n\nReason:\n{e}")
            return

        try:
            receipt_path = generate_receipt(
                sale_id=sale_id,
                sale_date=sale_date,
                sale_time=sale_time,
                buyer=buyer,
                phone=phone,
                sale_items=session.current_sale_items,
                total=total,
                paper_name="A4",
            )
        except Exception as e:
            log_exception("Receipt generation failed")
            messagebox.showwarning(
                "Receipt Warning",
                f"Sale was completed successfully, but the receipt could not be generated.\n\n{e}",
            )
            receipt_path = None

        session.cart.clear()
        self.update_cart()
        session.current_product = None

        self.barcode_value.config(text="Barcode: -")
        self.name_value.config(text="Product: -")
        self.manufacturer_value.config(text="Manufacturer: -")
        self.price_value.config(text="Price: -")
        self.stock_value.config(text="Stock: -", fg=COLOR_MUTED)

        self.set_status(f"Sale #{sale_id} completed successfully.")
        self.refresh_products_table()
        self.refresh_reports()
        self.refresh_sales_log()
        self.update_low_stock_badge()

        if receipt_path:
            self.show_sale_completed(sale_id, total, receipt_path)
        else:
            messagebox.showinfo("Sale Completed", f"Sale #{sale_id} completed successfully.\n\nTotal: {total:.2f}")

    def show_sale_completed(self, sale_id, total, receipt_path):
        popup = tk.Toplevel(self.root)
        popup.title("Sale Completed")
        popup.geometry("440x320")
        popup.resizable(False, False)
        popup.configure(bg=COLOR_BG)

        def on_close():
            messagebox.showinfo("Sale Completed", "Please press OK to close this window.", parent=popup)

        popup.protocol("WM_DELETE_WINDOW", on_close)
        popup.grab_set()

        tk.Label(popup, text="✓ Sale Completed", font=(FONT_FAMILY, 20, "bold"),
                 bg=COLOR_BG, fg=COLOR_SUCCESS_DARK).pack(pady=15)

        tk.Label(popup, text=f"Sale ID: {sale_id}\nTotal: {total:.2f}",
                 font=F_BODY, bg=COLOR_BG, fg=COLOR_TEXT).pack(pady=5)

        paper_frame = tk.Frame(popup, bg=COLOR_BG)
        paper_frame.pack(pady=15)

        tk.Label(paper_frame, text="Paper Size:", font=F_BODY_BOLD,
                 bg=COLOR_BG, fg=COLOR_TEXT).pack(side="left", padx=5)

        paper_var = tk.StringVar(value="A4")
        paper_combo = ttk.Combobox(paper_frame, textvariable=paper_var,
                                    values=list(PAPER_SIZES.keys()), state="readonly", width=18)
        paper_combo.pack(side="left")

        print_status = tk.Label(popup, text="", font=F_SMALL, bg=COLOR_BG, fg=COLOR_MUTED)
        print_status.pack(pady=5)
        print_count = {"n": 0}

        def do_print():
            selected_paper = paper_var.get()
            try:
                new_path = generate_receipt(
                    sale_id=sale_id,
                    sale_date=session.current_sale_date,
                    sale_time=session.current_sale_time,
                    buyer=session.current_sale_buyer,
                    phone=session.current_sale_phone,
                    sale_items=session.current_sale_items,
                    total=total,
                    paper_name=selected_paper,
                )
                if print_receipt(new_path):
                    print_count["n"] += 1
                    n = print_count["n"]
                    copies_word = "copy" if n == 1 else "copies"
                    print_status.config(
                        text=f"You printed {n} {copies_word}",
                        fg=COLOR_SUCCESS_DARK,
                    )
                else:
                    print_status.config(text="Printing failed. Try again.", fg=COLOR_DANGER)
            except Exception:
                log_exception("Printing from popup failed")
                print_status.config(text="Printing failed. Try again.", fg=COLOR_DANGER)

        buttons_frame = tk.Frame(popup, bg=COLOR_BG)
        buttons_frame.pack(pady=15)

        ttk.Button(buttons_frame, text="PRINT", style="Primary.TButton",
                   command=do_print).pack(side="left", padx=10)

        def finish():
            popup.grab_release()
            popup.destroy()

        ttk.Button(buttons_frame, text="OK", style="Success.TButton",
                   command=finish).pack(side="left", padx=10)

        popup.transient(self.root)
        popup.wait_window()
