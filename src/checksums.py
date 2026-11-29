"""Decimal long multiplication without converting full operands to integers."""

KARATSUBA_CUTOFF = 32


def _digits(number):
    if not isinstance(number, str) or not number or any(not "0" <= digit <= "9" for digit in number):
        raise ValueError("Operands must be nonempty ASCII decimal strings")
    return [ord(digit) - ord("0") for digit in reversed(number.lstrip("0") or "0")]


def _decimal(coefficients):
    carry, digits = 0, []
    for coefficient in coefficients:
        carry, digit = divmod(coefficient + carry, 10)
        digits.append(str(digit))
    while carry:
        carry, digit = divmod(carry, 10)
        digits.append(str(digit))
    return "".join(reversed(digits)).lstrip("0") or "0"


def _schoolbook(a, b):
    coefficients = [0] * (len(a) + len(b))
    for i, left in enumerate(a):
        for j, right in enumerate(b):
            coefficients[i + j] += left * right
    return coefficients


def schoolbook(left, right, *, count=None):
    a, b = _digits(left), _digits(right)
    if count is not None:
        count["digit_products"] = len(a) * len(b)
    return _decimal(_schoolbook(a, b))


def karatsuba(left, right, *, count=None):
    a, b = _digits(left), _digits(right)
    products = 0

    def add(a, b):
        longer, shorter = (a, b) if len(a) >= len(b) else (b, a)
        total = longer[:]
        for index, value in enumerate(shorter):
            total[index] += value
        return total

    def multiply(a, b):
        nonlocal products
        if min(len(a), len(b)) <= KARATSUBA_CUTOFF:
            products += len(a) * len(b)
            return _schoolbook(a, b)
        half = max(len(a), len(b)) // 2
        lo_a, hi_a = a[:half], a[half:]
        lo_b, hi_b = b[:half], b[half:]
        low = multiply(lo_a, lo_b)
        high = multiply(hi_a, hi_b)
        middle = multiply(add(lo_a, hi_a), add(lo_b, hi_b))
        for terms, sign in ((low, -1), (high, -1)):
            for index, value in enumerate(terms):
                middle[index] += sign * value
        result = [0] * (len(a) + len(b))
        for shift, terms in ((0, low), (half, middle), (2 * half, high)):
            for index, value in enumerate(terms):
                if value:
                    result[index + shift] += value
        return result

    result = _decimal(multiply(a, b))
    if count is not None:
        count["digit_products"] = products
    return result
