"""In-memory state of the running session: the cart and the last sale.

Nothing here is written to disk; the Excel workbook in `data_store` is the
persistent store. These values are re-assigned while the app runs, so other
modules read them as `session.cart`, `session.current_product`, and so on.
"""

cart = {}
current_product = None

current_sale_items = []
current_sale_date = ""
current_sale_time = ""
current_sale_buyer = ""
current_sale_phone = ""
