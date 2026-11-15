"""One Russian count rule (pure domain module, R24: no imports)."""


def ru_form(n, forms):
    """Pick the Russian noun form for the integer n.

    forms is (one, few, many) or (one, other); with two entries the second
    serves both few and many.
    """
    n = int(n)
    one = n % 10 == 1 and n % 100 != 11
    if len(forms) == 2:
        return forms[0] if one else forms[1]
    if one:
        return forms[0]
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return forms[1]
    return forms[2]
