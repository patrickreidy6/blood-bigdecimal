"""Compare the Blood package with Python's decimal module in a temporary copy."""

import argparse
from decimal import Context, Decimal
from pathlib import Path
from random import Random
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
MODES = {
    "HalfEven": "ROUND_HALF_EVEN",
    "HalfAwayFromZero": "ROUND_HALF_UP",
    "HalfTowardZero": "ROUND_HALF_DOWN",
    "TowardZero": "ROUND_DOWN",
    "AwayFromZero": "ROUND_UP",
    "Ceiling": "ROUND_CEILING",
    "Floor": "ROUND_FLOOR",
}
PRECISIONS = (1, 2, 9, 10, 18, 40, 80)


def fixed(value):
    # BigDec has a single, nonnegative zero and preserves its scale.
    return format(value.copy_abs() if value.is_zero() else value, "f")


def operand(rng):
    width = rng.choice([1, 8, 9, 10, 18, 19, 40, 75])
    mantissa = rng.randrange(10 ** (width - 1), 10**width)
    return Decimal(f"{rng.choice(['', '-'])}{mantissa}e{rng.randint(-90, 60)}")


def arithmetic_cases(mode):
    rng = Random(3351)
    for p in PRECISIONS:
        ctx = Context(prec=p, rounding=mode)
        scale_ctx = Context(prec=300, rounding=mode)
        pairs = [
            (Decimal("1.000"), Decimal("0.99999999999999999999999999999")),
            (Decimal("-2.500000000"), Decimal("1e-150")),
            (Decimal("0.00"), Decimal("-3.0")),
            (Decimal("0.99999999999999999999999999999"), Decimal("-1.000")),
            (Decimal("5.0"), Decimal("2")),
            (Decimal("123456789.000"), Decimal("-123456789")),
        ]
        pairs.extend((operand(rng), operand(rng)) for _ in range(8))
        for x, y in pairs:
            places = rng.randint(-15, 20)
            expected = (
                ctx.add(x, y), ctx.subtract(x, y), ctx.multiply(x, y),
                ctx.divide(x, y), ctx.plus(x),
                scale_ctx.quantize(x, Decimal(f"1e{-places}")),
            )
            answers = ", ".join(f'"{fixed(v)}"' for v in expected)
            yield f'({p}u32, "{x}", "{y}", {places}, {answers})'


def generate(extended):
    yield "namespace bigdecimal"
    for name, mode in MODES.items():
        yield f'test "Python arithmetic {name}" {{'
        yield "    let cases: Vec<(u32, str, str, i64, str, str, str, str, str, str)> = ["
        for row in arithmetic_cases(mode):
            yield f"        {row},"
        yield "    ]"
        yield "    for (prec, xs, ys, places, a, s, m, d, r, q) in cases {"
        yield f"        let c = big_context(prec, .{name})?"
        yield """        let x = big_parse(xs)?
        let y = big_parse(ys)?
        assert big_to_fixed_str(big_add(x, y, c)) == a
        assert big_to_fixed_str(big_sub(x, y, c)) == s
        assert big_to_fixed_str(big_mul(x, y, c)) == m
        assert big_to_fixed_str(big_div(x, y, c)?) == d
        assert big_to_fixed_str(big_round_ctx(x, c)) == r
        assert big_to_fixed_str(big_quantize(x, places, c.rounding)) == q
    }
}"""
    # Python always uses half-even for these three operations.
    for op, inputs in {
        "sqrt": ["0.000", "4.00", "0.000081", "1.5625000000000000000001", "2", "3e87", "7e-100"],
        "ln": ["0.001", "0.99", "0.999999999999999999999999", "1.01", "10", "7e80"],
        "exp": ["-100", "-1", "1e-100", "0.12345", "1", "10", "90.25"],
    }.items():
        yield f'test "Python {op}" {{'
        yield "    let cases: Vec<(u32, str, str)> = ["
        for p in (2, 9, 40, 110):
            ctx = Context(prec=p)
            for text in inputs:
                result = getattr(ctx, op)(Decimal(text))
                yield f'        ({p}u32, "{text}", "{fixed(result)}"),'
        yield "    ]"
        yield "    for (prec, xs, expected) in cases {"
        yield "        let c = big_context(prec, .HalfEven)?"
        yield f"        assert big_to_fixed_str(big_{op}(big_parse(xs)?, c)?) == expected"
        yield "    }"
        yield "}"
    if extended:
        # These require more than 512 terms and can exceed the VM step budget.
        for op, text in (("ln", "1.01"), ("exp", "1")):
            result = getattr(Context(prec=2500), op)(Decimal(text))
            yield f'test "Python {op} at 2500 digits" {{'
            yield "    let c = big_context(2500u32, .HalfEven)?"
            yield f'    assert big_to_fixed_str(big_{op}(big_parse("{text}")?, c)?) == "{fixed(result)}"'
            yield "}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extended", action="store_true", help="include 2500-digit cases and use the native engine")
    args = parser.parse_args()
    engine = "native" if args.extended else "vm"
    with tempfile.TemporaryDirectory(prefix="bigdecimal-") as tmp:
        for name in ("package.blood", "bigdecimal.blood"):
            shutil.copyfile(ROOT / name, Path(tmp, name))
        Path(tmp, "reference_tests.blood").write_text("\n".join(generate(args.extended)) + "\n", encoding="utf-8")
        subprocess.run(["blood", "test", "--engine", engine], cwd=tmp, check=True)


if __name__ == "__main__":
    main()
