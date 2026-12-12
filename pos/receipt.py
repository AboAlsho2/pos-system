"""PDF receipts: Arabic, right-to-left, drawn with reportlab."""
import os

from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from reportlab.platypus import Table, TableStyle

from . import arabic, config
from .arabic import ar, register_arabic_font
from .constants import PAPER_SIZES
from .logging_setup import log_exception


def generate_receipt(
    sale_id,
    sale_date,
    sale_time,
    buyer,
    sale_items,
    total,
    paper_name,
    phone=""
):
    register_arabic_font()

    os.makedirs(config.RECEIPTS_FOLDER, exist_ok=True)

    width_mm, height_mm = PAPER_SIZES[paper_name]

    width = width_mm * 72 / 25.4
    height = height_mm * 72 / 25.4

    file_path = os.path.join(
        config.RECEIPTS_FOLDER,
        f"Sale_{sale_id}.pdf"
    )

    c = canvas.Canvas(
        file_path,
        pagesize=(width, height)
    )

    # =========================================================
    # FONTS
    # =========================================================

    font_name = (
        "ArialArabic"
        if arabic.ARABIC_FONT_OK
        else "Helvetica"
    )

    # =========================================================
    # PAGE BORDER
    # =========================================================

    border_margin = 12 * 72 / 25.4

    c.setLineWidth(0.8)

    c.rect(
        border_margin,
        border_margin,
        width - (2 * border_margin),
        height - (2 * border_margin)
    )

    # =========================================================
    # FIXED AREAS
    # =========================================================

    # Top area
    top_y = height - border_margin - 8

    # Footer area is FIXED
    footer_bottom = border_margin + 12

    # Footer starts around this point
    footer_top = border_margin + 78

    # Products are allowed only inside this area
    products_top = top_y - 145
    products_bottom = footer_top + 55

    # =========================================================
    # FONT SIZES
    # =========================================================

    if width_mm <= 58:
        title_size = 9
        body_size = 7
        table_size = 6
        footer_size = 8

    elif width_mm <= 80:
        title_size = 11
        body_size = 8
        table_size = 7
        footer_size = 9

    else:
        # A4
        title_size = 15
        body_size = 10
        table_size = 9
        footer_size = 12

    # =========================================================
    # LOGO
    # =========================================================

    y = top_y

    if config.LOGO_PATH and os.path.exists(config.LOGO_PATH):

        try:
            img_reader = ImageReader(config.LOGO_PATH)

            img_w, img_h = img_reader.getSize()

            # Small logo
            max_logo_w = 45 * 72 / 25.4
            max_logo_h = 28 * 72 / 25.4

            scale = min(
                max_logo_w / img_w,
                max_logo_h / img_h,
                1.0
            )

            draw_w = img_w * scale
            draw_h = img_h * scale

            c.drawImage(
                img_reader,
                (width - draw_w) / 2,
                y - draw_h,
                width=draw_w,
                height=draw_h,
                mask="auto",
                preserveAspectRatio=True,
            )

            y -= draw_h + 18

        except Exception:
            log_exception(
                "Failed to draw logo on receipt"
            )

    # =========================================================
    # TITLE
    # =========================================================

    c.setFont(
        font_name,
        title_size
    )

    c.drawCentredString(
        width / 2,
        y,
        ar("فاتورة بيع منتجات المعرض الفنى")
    )

    y -= title_size + 2

    c.drawCentredString(
        width / 2,
        y,
        ar("لجمعية المحاربين القدماء وضحايا الحرب")
    )

    y -= title_size + 2

    c.drawCentredString(
        width / 2,
        y,
        ar("(أكتوبر ٢٠٢٦)")
    )

    # =========================================================
    # INVOICE INFO
    # =========================================================

    y -= 18

    right_x = width - border_margin - 30
    left_x = border_margin + 30

    c.setFont(
        font_name,
        body_size
    )

    # Right side

    c.drawRightString(
        right_x,
        y,
        ar(f"رقم الفاتورة : {sale_id}")
    )

    y -= body_size + 4

    c.drawRightString(
        right_x,
        y,
        ar(f"جهة الشراء : {buyer}")
    )

    # Left side

    info_y = y + body_size + 4

    c.drawString(
        left_x,
        info_y,
        ar(f"التاريخ : {sale_date}")
    )

    info_y -= body_size + 4

    c.drawString(
        left_x,
        info_y,
        ar(f"الوقت : {sale_time}")
    )

    # =========================================================
    # SEPARATOR
    # =========================================================


    if phone:
        y -= body_size + 4
        c.setFont(font_name, body_size)
        c.drawRightString(
            right_x,
            y,
            ar(f"رقم التليفون : {phone}")
        )

    separator_y = y - 14

    c.line(
        border_margin + 8,
        separator_y,
        width - border_margin - 8,
        separator_y
    )

    products_top = separator_y - 10

    # =========================================================
    # PRODUCTS TABLE
    # =========================================================

    table_data = [
        [
            ar("الإجمالي"),
            ar("سعر القطعة"),
            ar("العدد"),
            ar("اسم الصنف"),
            ar("اسم المحارب / الورشة"),
        ]
    ]

    for item in sale_items:

        name = str(
            item.get("name", "")
        )

        manufacturer = str(
            item.get("manufacturer", "")
        )

        qty = int(
            item.get("qty", 0)
        )

        price = float(
            item.get("price", 0)
        )

        item_total = qty * price

        table_data.append(
            [
                f"{item_total:.2f}",
                f"{price:.2f}",
                str(qty),
                ar(name),
                ar(manufacturer),
            ]
        )

    table_data.append([f"{total:.2f}", ar("الإجمالي"), "", "", ""])

    available_width = (
        width
        - (2 * border_margin)
        - 16
    )

    # A4 proportions
    col_widths = [
        available_width * 0.18,  # Total
        available_width * 0.18,  # Unit price
        available_width * 0.12,  # Qty
        available_width * 0.30,  # Product
        available_width * 0.22,  # Manufacturer
    ]

    table = Table(
        table_data,
        colWidths=col_widths,
        repeatRows=1,
        hAlign="CENTER"
    )

    # ---------------------------------------------------------
    # Dynamic table compression
    # ---------------------------------------------------------

    item_count = len(sale_items)

    if item_count <= 10:
        current_table_size = table_size
        vertical_padding = 5

    elif item_count <= 20:
        current_table_size = 8
        vertical_padding = 3

    elif item_count <= 35:
        current_table_size = 7
        vertical_padding = 2

    else:
        current_table_size = 6
        vertical_padding = 1

    table.setStyle(
        TableStyle(
            [
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.8,
                    colors.black
                ),

                (
                    "FONTNAME",
                    (0, 0),
                    (-1, -1),
                    font_name
                ),

                (
                    "FONTSIZE",
                    (0, 0),
                    (-1, -1),
                    current_table_size
                ),

                (
                    "ALIGN",
                    (0, 0),
                    (-1, -1),
                    "CENTER"
                ),

                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "MIDDLE"
                ),

                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    vertical_padding
                ),

                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    vertical_padding
                ),

                (
                    "LEFTPADDING",
                    (0, 0),
                    (-1, -1),
                    3
                ),

                (
                    "RIGHTPADDING",
                    (0, 0),
                    (-1, -1),
                    3
                ),
            ]
        )
    )

    def style_total_row(size):
        table.setStyle(
            TableStyle(
                [
                    ("SPAN", (1, -1), (4, -1)),
                    ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#D9D9D9")),
                    ("FONTSIZE", (0, -1), (-1, -1), size),
                    ("TOPPADDING", (0, -1), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, -1), (-1, -1), 6),
                    ("BOX", (0, -1), (-1, -1), 1.8, colors.black),
                ]
            )
        )

    style_total_row(current_table_size + 6)

    table_width, table_height = table.wrap(
        available_width,
        products_top - products_bottom
    )

    # ---------------------------------------------------------
    # If table is too tall
    # ---------------------------------------------------------

    max_table_height = (
        products_top
        - products_bottom
    )

    if table_height > max_table_height:

        # Try a very compact version
        table.setStyle(
            TableStyle(
                [
                    (
                        "FONTSIZE",
                        (0, 0),
                        (-1, -1),
                        5
                    ),

                    (
                        "TOPPADDING",
                        (0, 0),
                        (-1, -1),
                        0.5
                    ),

                    (
                        "BOTTOMPADDING",
                        (0, 0),
                        (-1, -1),
                        0.5
                    ),
                ]
            )
        )

        style_total_row(8)

        table_width, table_height = table.wrap(
            available_width,
            max_table_height
        )

    # ---------------------------------------------------------
    # Draw table CENTERED in its area
    # ---------------------------------------------------------

    table_x = (
        width - table_width
    ) / 2

    table_y = products_top - table_height


   # table_y = (
   # products_bottom
   # + (
   #     max_table_height
   #     - table_height
   # ) / 2
   # )

    table.drawOn(
        c,
        table_x,
        table_y
    )



    # =========================================================
    # SIGNATURES - FIXED
    # =========================================================

    signature_y = footer_top - 5

    c.setFont(
        font_name,
        body_size + 1
    )

    # Right - Al Mosalem
    c.drawRightString(
        width - border_margin - 30,
        signature_y,
        ar("المسلم /")
    )

    # Left - Al Mostalem
    c.drawString(
        border_margin + 150,
        signature_y,
        ar("المستلم /")
    )

    signature_line_y = signature_y - 18


    # =========================================================
    # FOOTER - FIXED AT BOTTOM
    # =========================================================

    footer_y = border_margin + 35

    c.setFont(
        font_name,
        footer_size
    )

    c.drawCentredString(
        width / 2,
        footer_y + 10,
        ar("مع تحيات")
    )

    c.drawCentredString(
        width / 2,
        footer_y - 4,
        ar("جمعية المحاربين القدماء وضحايا الحرب")
    )


    # =========================================================
    # SEPARATOR BETWEEN SIGNATURES AND FOOTER
    # =========================================================

    separator_footer_y = footer_top - 15

    c.setLineWidth(0.8)

    c.line(
        border_margin + 20,
        separator_footer_y,
        width - border_margin - 20,
        separator_footer_y
    )
    # =========================================================
    # SAVE
    # =========================================================

    c.save()

    return file_path
