def grouped(value, decimals=0):
    text = f"{abs(value):.{decimals}f}"
    whole, _, fraction = text.partition(".")
    head, tail = whole[:-3], whole[-3:]
    parts = []
    while head:
        parts.insert(0, head[-2:])
        head = head[:-2]
    joined = ",".join(parts + [tail])
    sign = "-" if value < 0 and float(text) else ""
    return f"{sign}{joined}.{fraction}" if fraction else sign + joined


def inr(value, decimals=0):
    text = grouped(value, decimals)
    return f"-₹{text[1:]}" if text.startswith("-") else f"₹{text}"


def lakh(value):
    return f"{'-' if value < 0 else ''}₹{abs(value) / 1e5:,.2f} lakh"


def crore(value):
    return f"₹{value / 1e7:,.2f} crore"


def pct(value, decimals=2):
    return f"{value * 100:.{decimals}f}%"
