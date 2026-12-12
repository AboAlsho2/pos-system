"""Products tab: browse, search, add, edit and delete products."""
import tkinter as tk
from tkinter import messagebox, ttk

from .. import config, data_store
from ..constants import (
    COLOR_BG,
    COLOR_CARD,
    COLOR_DANGER,
    COLOR_TEXT,
    F_BODY,
    F_BODY_BOLD,
    F_SMALL,
    F_SUBTITLE,
)
from ..data_store import (
    build_product_cache,
    find_product,
    get_all_products,
    safe_save_excel,
)
from ..logging_setup import log_exception
from .styles import card_frame


class ProductsTabMixin:
    def _build_products_tab(self):
        container = ttk.Frame(self.products_tab)
        container.pack(fill="both", expand=True, padx=4, pady=4)

        card = card_frame(container)
        card.pack(fill="both", expand=True)

        header = tk.Frame(card, bg=COLOR_CARD)
        header.pack(fill="x", padx=16, pady=(14, 6))

        tk.Label(header, text="Products", bg=COLOR_CARD, fg=COLOR_TEXT,
                 font=F_SUBTITLE).pack(side="left")

        ttk.Button(header, text="＋ Add Product", style="Primary.TButton",
                   command=self.open_add_product_dialog).pack(side="right", padx=4)
        ttk.Button(header, text="Delete", style="Danger.TButton",
                   command=self.delete_selected_product).pack(side="right", padx=4)
        ttk.Button(header, text="Edit", style="Muted.TButton",
                   command=self.open_edit_product_dialog).pack(side="right", padx=4)

        search_row = tk.Frame(card, bg=COLOR_CARD)
        search_row.pack(fill="x", padx=16, pady=(0, 10))

        tk.Label(search_row, text="🔍", bg=COLOR_CARD, font=F_BODY).pack(side="left")
        self.product_search_var = tk.StringVar()
        self.product_search_var.trace_add("write", lambda *a: self.refresh_products_table())
        search_entry = ttk.Entry(search_row, textvariable=self.product_search_var, font=F_BODY)
        search_entry.pack(side="left", fill="x", expand=True, padx=8, ipady=4)

        table_frame = tk.Frame(card, bg=COLOR_CARD)
        table_frame.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        self.products_table = ttk.Treeview(
            table_frame, columns=("Barcode", "Name","Manufacturer", "Price", "Stock"),
            show="headings", height=16,
        )
        for col, w, anchor in [("Barcode", 180, "w"), ("Name", 360, "w"),
                                ("Manufacturer", 220, "w"), ("Price", 120, "center"), ("Stock", 120, "center")]:
            self.products_table.heading(col, text=col)
            self.products_table.column(col, width=w, anchor=anchor)

        self.products_table.tag_configure("low_stock", foreground=COLOR_DANGER)

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.products_table.yview)
        self.products_table.configure(yscrollcommand=scrollbar.set)
        self.products_table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="left", fill="y")

        self.products_table.bind("<Double-1>", lambda e: self.open_edit_product_dialog())

    def refresh_products_table(self):
        if data_store.ws is None:
            return

        for item in self.products_table.get_children():
            self.products_table.delete(item)

        query = self.product_search_var.get().strip().lower() if hasattr(self, "product_search_var") else ""

        for product in get_all_products():
            if query:
                if (
                    query not in product["name"].lower()
                    and query not in product["barcode"].lower()
                    and query not in product["manufacturer"].lower()
                ):
                    continue

            tags = ("low_stock",) if product["stock"] <= config.LOW_STOCK_THRESHOLD else ()
            self.products_table.insert(
                "", "end", iid=product["barcode"],
                values=(product["barcode"], product["name"], product["manufacturer"],
                        f"{product['price']:.2f}", product["stock"]),
                tags=tags,
            )

        self.update_low_stock_badge()

    def update_low_stock_badge(self):
        if data_store.ws is None:
            self.low_stock_label.config(text="")
            return
        low_count = sum(1 for p in get_all_products() if p["stock"] <= config.LOW_STOCK_THRESHOLD)
        if low_count > 0:
            self.low_stock_label.config(text=f"⚠ {low_count} product(s) low on stock")
        else:
            self.low_stock_label.config(text="")

    def open_add_product_dialog(self):
        self._open_product_dialog(mode="add")

    def open_edit_product_dialog(self):
        selected = self.products_table.selection()
        if not selected:
            messagebox.showinfo("Edit Product", "Please select a product to edit.")
            return
        barcode = selected[0]
        product = find_product(barcode)
        if product is None:
            messagebox.showerror("Edit Product", "Product not found.")
            return
        self._open_product_dialog(mode="edit", product=product)

    def _open_product_dialog(self, mode, product=None):
        """Add/Edit product dialog.

        IMPORTANT layout fix: the Save/Cancel buttons are packed to the BOTTOM
        of the dialog FIRST, before the form fields are added. In tkinter's
        pack geometry manager, whatever is packed first reserves its space
        first -- so the buttons always stay visible no matter how much room
        the fields end up needing, instead of being pushed off the bottom of
        a fixed-size window. Enter also triggers Save from any field.
        """
        dialog = tk.Toplevel(self.root)
        dialog.title("Add Product" if mode == "add" else "Edit Product")
        dialog.geometry("420x480")
        dialog.minsize(380, 420)
        dialog.configure(bg=COLOR_BG)
        dialog.transient(self.root)
        dialog.grab_set()

        fields = {}
        entries = []

        # Buttons + error label reserved at the bottom FIRST.
        buttons = tk.Frame(dialog, bg=COLOR_BG)
        buttons.pack(side="bottom", pady=16)

        error_label = tk.Label(dialog, text="", bg=COLOR_BG, fg=COLOR_DANGER,
                                font=F_SMALL, wraplength=380, justify="left")
        error_label.pack(side="bottom", padx=20, pady=(6, 0))

        content = tk.Frame(dialog, bg=COLOR_BG)
        content.pack(side="top", fill="both", expand=True)

        def add_field(label_text, initial="", readonly=False):
            tk.Label(content, text=label_text, bg=COLOR_BG, fg=COLOR_TEXT,
                     font=F_BODY_BOLD).pack(anchor="w", padx=20, pady=(14, 2))
            var = tk.StringVar(value=str(initial))
            entry = tk.Entry(content, textvariable=var, font=F_BODY,
                              relief="solid", bd=1,
                              bg="#F1F5F9" if readonly else "#FFFFFF",
                              state=("readonly" if readonly else "normal"),
                              readonlybackground="#F1F5F9")
            entry.pack(fill="x", padx=20, ipady=5)
            fields[label_text] = var
            entries.append(entry)
            return entry

        add_field("Barcode", product["barcode"] if product else "", readonly=(mode == "edit"))
        add_field("Product Name", product["name"] if product else "")
        add_field("Manufacturer", product["manufacturer"] if product else "")
        add_field("Price", f"{product['price']:.2f}" if product else "")
        add_field("Stock", product["stock"] if product else "")

        def save(event=None):
            barcode_val = fields["Barcode"].get().strip()
            name_val = fields["Product Name"].get().strip()
            manufacturer_val = fields["Manufacturer"].get().strip()
            price_raw = fields["Price"].get().strip()
            stock_raw = fields["Stock"].get().strip()

            if not barcode_val or not name_val or not manufacturer_val:
                error_label.config(text="Barcode, Name and Manufacturer are required.")
                return
            try:
                price_val = float(price_raw)
                if price_val < 0:
                    raise ValueError
            except ValueError:
                error_label.config(text="Price must be a non-negative number.")
                return
            try:
                stock_val = int(stock_raw)
                if stock_val < 0:
                    raise ValueError
            except ValueError:
                error_label.config(text="Stock must be a non-negative integer.")
                return

            if mode == "add":
                if barcode_val in data_store.PRODUCT_CACHE:
                    error_label.config(text="A product with this barcode already exists.")
                    return
                new_row = data_store.ws.max_row + 1
                data_store.ws.cell(new_row, 1).value = barcode_val
                data_store.ws.cell(new_row, 2).value = name_val
                data_store.ws.cell(new_row, 3).value = price_val
                data_store.ws.cell(new_row, 4).value = stock_val
                data_store.ws.cell(new_row, 5).value = manufacturer_val
            else:
                row_number = product["row"]
                data_store.ws.cell(row_number, 2).value = name_val
                data_store.ws.cell(row_number, 3).value = price_val
                data_store.ws.cell(row_number, 4).value = stock_val
                data_store.ws.cell(row_number, 5).value = manufacturer_val

            if not safe_save_excel():
                error_label.config(text="Could not save Excel file (is it open elsewhere?).")
                messagebox.showerror(
                    "Save Failed",
                    "Could not save the Excel file.\n\n"
                    "Please make sure Products.xlsx is not currently open in Excel "
                    "or any other program, then press Save again.",
                    parent=dialog,
                )
                return

            build_product_cache()
            self.refresh_products_table()
            self.refresh_reports()
            self.set_status(f"Product '{name_val}' saved.")

            action_word = "added" if mode == "add" else "updated"
            messagebox.showinfo(
                "Success",
                f"Product '{name_val}' was {action_word} successfully.\n\n"
                f"Price: {price_val:.2f}\nStock: {stock_val}",
                parent=dialog,
            )
            dialog.destroy()

        ttk.Button(buttons, text="Save", style="Success.TButton", command=save).pack(side="left", padx=8)
        ttk.Button(buttons, text="Cancel", style="Muted.TButton",
                   command=dialog.destroy).pack(side="left", padx=8)

        # Enter triggers Save from any field, or from the dialog itself.
        for entry in entries:
            entry.bind("<Return>", save)
        dialog.bind("<Return>", save)
        dialog.bind("<Escape>", lambda e: dialog.destroy())

        focus_index = 1 if mode == "edit" else 0
        entries[focus_index].focus_set()

    def delete_selected_product(self):
        selected = self.products_table.selection()
        if not selected:
            messagebox.showinfo("Delete Product", "Please select a product to delete.")
            return
        barcode = selected[0]
        product = find_product(barcode)
        if product is None:
            messagebox.showerror("Delete Product", "Product not found.")
            return

        if not messagebox.askyesno(
            "Delete Product", f"Delete '{product['name']}' (barcode {barcode})?\n\nThis cannot be undone."
        ):
            return

        try:
            data_store.ws.delete_rows(product["row"], 1)
            if not safe_save_excel():
                raise PermissionError(
                    "Could not save Excel file. Make sure it is not open in Excel or another program."
                )
        except Exception as e:
            log_exception("Delete product failed")
            messagebox.showerror("Delete Failed", str(e))
            return

        build_product_cache()
        self.refresh_products_table()
        self.refresh_reports()
        self.set_status(f"Product '{product['name']}' deleted.")
