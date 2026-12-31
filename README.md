# blood-bigdecimal

[![Written in Blood](.github/blood.svg)](https://github.com/anomalyco/blood)

Arbitrary-precision decimal arithmetic for [Blood](https://github.com/anomalyco/blood). Choose the number of significant digits for a calculation, then round the result to a fixed number of decimal places when needed.

The library stores decimal digits in groups of nine. It uses integer arithmetic throughout, has no external dependencies, and requests no host capabilities (`caps: []`).

## Install

[BloodPkg lists this package](https://bloodpkg.org/pkg/patrickreidy6/blood-bigdecimal/). To install v0.1.0 from GitHub, run this in a Blood project.

```sh
blood pkg add github:patrickreidy6/blood-bigdecimal@v0.1.0 --name bigdecimal
```

The `--name bigdecimal` flag supplies the package name because the repository name contains a hyphen. This release targets Blood 0.0.23 and 0.0.26.

## Try it

Save this as `demo_tests.blood` in a package named `demo` and run `blood test --engine vm`.

```blood
namespace demo

test "split a bill and round each share to cents" {
    let ctx = bigdecimal.big_context(40u32, .HalfEven)?
    let total = bigdecimal.big_parse("125.00")?
    let share = bigdecimal.big_div(total, bigdecimal.big_from_i64(8), ctx)?
    assert bigdecimal.big_to_fixed_str(share) == "15.625"

    let cents = bigdecimal.big_quantize(share, 2, .HalfEven)
    assert bigdecimal.big_to_fixed_str(cents) == "15.62"
}
```

The context allows 40 significant digits. The final step keeps two decimal places. Exactly halfway between `15.62` and `15.63`, half-even picks `15.62` because its last digit is even. Use `.HalfAwayFromZero` for `15.63`.

## API

All functions below live in `bigdecimal`. In Blood, use `?` to propagate a possible `BigDecErr`, as in the example.

| Task | Functions |
| --- | --- |
| Choose precision and rounding | `big_context(prec, rounding)?`, `big_precision(ctx)` |
| Create a value exactly | `big_parse(text)?`, `big_from_i64(n)`, `big_zero()` |
| Calculate with a context | `big_add(a, b, ctx)`, `big_sub(a, b, ctx)`, `big_mul(a, b, ctx)`, `big_div(a, b, ctx)?` |
| Square root, natural logarithm and exponential | `big_sqrt(x, ctx)?`, `big_ln(x, ctx)?`, `big_exp(x, ctx)?` |
| Compare and inspect | `big_cmp(a, b)`, `big_is_zero(x)`, `big_exponent(x)`, `big_abs(x)`, `big_neg(x)` |
| Round or format | `big_round_ctx(x, ctx)`, `big_quantize(x, places, mode)`, `big_to_fixed_str(x)` |

The seven rounding modes are `HalfEven`, `HalfAwayFromZero`, `HalfTowardZero`, `TowardZero`, `AwayFromZero`, `Ceiling` and `Floor`. A negative number of places rounds to the left of the decimal point. For example, `-2` rounds to hundreds.

For exact comparisons, pass the original text to `big_parse` before any conversion that might round it. `big_cmp` treats `1.20` and `1.2` as equal and distinguishes both from `1.20000000000000000000000000001`. Keep the original text separately if you need to reproduce the spelling. Use `big_quantize` when the result needs a fixed number of decimal places.

### Behavior and limits

- Inputs are finite decimal numbers with an optional sign, decimal point and scientific exponent. Zero keeps its scale and has no sign. There are no infinities, NaNs, status flags or traps for inexact arithmetic.
- Arithmetic and square root round once to the requested precision. The implementation uses the exact division remainder or compares the square of an integer root with the original input to resolve ties. The [General Decimal Arithmetic specification](https://speleotrove.com/decimal/daops.html) describes the rounding and preferred exponents used as references.
- `big_ln` and `big_exp` use extra working digits. They are approximations. Correct rounding of the last digit for every input is not guaranteed.
- `Malformed` covers invalid text and explicit exponents outside ±1,000,000,000. `InvalidPrecision` covers zero precision or insufficient room for 32 guard digits in a `u32`. `DivByZero` reports a zero divisor. `Domain` covers negative square roots, nonpositive logarithms and exponentials whose reduction factor `round(x / ln(10))` exceeds 10¹² in magnitude.
- Bound input length, precision, exponent and scale for your application. Fixed-point formatting writes every digit, including implied zeros. Large shifts can exhaust memory. Exponents, their intermediate calculations and the negation of `places` must fit in `i64`.

## Verify and contribute

```sh
blood check
blood lint
blood test --engine vm
python3 scripts/compare.py
```

The optional Python 3.10+ check generates reproducible cases in a temporary package using [Python Decimal](https://docs.python.org/3/library/decimal.html). It compares arithmetic under all seven modes and tests square root, logarithm and exponential with half-even rounding. With a native Blood toolchain, run `python3 scripts/compare.py --extended` to include two 2,500-digit cases.

Issues and pull requests are welcome. For a numerical discrepancy, include the input strings, precision, rounding mode, Blood version, expected result and actual result. Please add a regression test with a fix.

This independent community package grew out of [Blood issue #3351](https://github.com/anomalyco/blood/issues/3351) and the [original gist](https://gist.github.com/patrickreidy6/89d7529866f036ec78d0412d844701a9). If migrating from the gist, construct contexts with `big_context(...)?` and use the public functions to create decimals. Their internal representation is private.

Maintainer: [@patrickreidy6](https://github.com/patrickreidy6) · [MIT license](LICENSE) · Developed with AI assistance.
