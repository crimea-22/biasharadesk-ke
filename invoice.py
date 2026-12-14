import re, urllib.parse
from fpdf import FPDF

def _t(s): return str(s).encode("latin-1", "replace").decode("latin-1")

def norm_phone(p):
    d = re.sub(r"\D", "", p or "")
    if d.startswith("0") and len(d) == 10: d = "254" + d[1:]
    elif len(d) == 9: d = "254" + d
    return d

def wa_link(phone, text):
    """Click-to-chat link. Swap for WhatsApp Business API sender later."""
    n = norm_phone(phone)
    return f"https://wa.me/{n}?text={urllib.parse.quote(text)}"

def invoice_pdf(biz, o, items, pays):
    total, paid = float(o["total"]), float(o["paid"])
    pdf = FPDF(); pdf.add_page()
    pdf.set_fill_color(11, 110, 79); pdf.rect(0, 0, 210, 28, "F")
    pdf.set_text_color(255); pdf.set_font("Helvetica", "B", 18); pdf.set_xy(10, 8)
    pdf.cell(120, 10, _t(biz["name"])); pdf.cell(0, 10, "INVOICE", align="R")
    pdf.set_text_color(0); pdf.set_xy(10, 34); pdf.set_font("Helvetica", "", 10)
    for l in [f"Invoice no: {o['order_no'].replace('ORD', 'INV')}", f"Date: {str(o['created_at'])[:10]}",
              f"Bill to: {o['customer']}  {o['phone'] or ''}", f"Seller phone: {biz.get('phone') or '-'}"]:
        pdf.cell(0, 6, _t(l), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4); pdf.set_font("Helvetica", "B", 10); pdf.set_fill_color(230, 240, 235)
    for w, h in [(90, "Item"), (20, "Qty"), (38, "Price"), (42, "Amount")]: pdf.cell(w, 8, h, fill=True, border=0)
    pdf.ln(); pdf.set_font("Helvetica", "", 10)
    for _, i in items.iterrows():
        pdf.cell(90, 7, _t(i["name"])[:45]); pdf.cell(20, 7, str(i["qty"]))
        pdf.cell(38, 7, f"{float(i['price']):,.0f}"); pdf.cell(42, 7, f"{i['qty'] * float(i['price']):,.0f}"); pdf.ln()
    pdf.ln(3); pdf.set_font("Helvetica", "B", 11)
    for k, v in [("Total", total), ("Paid", paid), ("Balance due", total - paid)]:
        pdf.cell(148, 7, k, align="R"); pdf.cell(42, 7, f"KSh {v:,.0f}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6); pdf.set_font("Helvetica", "B", 10); pdf.cell(0, 6, "Payment instructions", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10); pdf.multi_cell(0, 5, _t(biz.get("payment_instructions") or "Contact the seller to pay."))
    return bytes(pdf.output())
