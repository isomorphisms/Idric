# Signed OCP FP8 in canonical Idriç

[Flexible Pipes #83](https://github.com/isomorphisms/flexible-pipes/issues/83)
specifies two signed 8-bit formats. `Prelude.LowPrecision.E4M3` and
`Prelude.LowPrecision.E5M2` accept all 256 payloads. Their source types
reject implicit interchange in both directions. Neither E5M3 nor UE5M3 is
an alias in the Prelude.

| Type | Sign, exponent, fraction bits | Bias | Largest finite | Infinity magnitude | NaN magnitudes |
| --- | --- | --- | --- | --- | --- |
| E4M3 | 1, 4, 3 | 7 | 448 (0x7e) | none | 0x7f |
| E5M2 | 1, 5, 2 | 15 | 57344 (0x7b) | 0x7c | 0x7d–0x7f |

Each finite payload decodes to an integer numerator and a positive
denominator. Inspect the sign separately to distinguish the two zeros.
Infinity and NaN return `Nothing` from the fraction decoder.

## Exact rational conversion

`e4m3_from_exact_fraction` and `e5m2_from_exact_fraction` compare distances
to the 127 and 124 nonnegative finite magnitudes respectively, using exact
integer multiplication. Equidistant candidates select the even code.
The result saturates at the maximum finite magnitude. A negative fraction
rounding to zero retains the negative sign. The explicit zero sign matters
only for a zero numerator. Nonpositive denominators return `Nothing`.

Run `./edric test --only idris2/basic/ocp_fp8` after building the compiler.
The [suite](../_/tests/idris2/basic/ocp_fp8/) covers all 256 byte values
per format, including 254 finite E4M3 values and 248 finite E5M2 values
counting both signs of zero. It checks each finite value against an
independent integer grid and requantizes the decoded fraction. For each
of the 249 adjacent pairs of finite magnitudes it checks the midpoint and
a small perturbation on either side with both signs and both zero flags.
It also checks signed underflow, saturation, invalid denominators and the
reason each ill-typed source failed.

## Arithmetic boundary

The historical [compact types branch](https://github.com/isomorphisms/Idric/pull/120)
provided a binary32 primitive. Arithmetic requires the compiler to widen
each operand to binary32, perform one operation and requantize. A host
`Double` would change that contract. The exact rational conversion supplies
no arithmetic API, backend ABI or target execution evidence.
