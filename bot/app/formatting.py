"""Formateo de importes y textos en español."""


def fmt_eur(amount) -> str:
    """Formatea un importe como 1.234,56 €."""
    s = f"{float(amount):,.2f}"
    s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{s} €"
