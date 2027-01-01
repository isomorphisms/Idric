# Signed FP8 source acceptance

The domain is the 256 payloads of each of two distinct signed types, E4M3 and
E5M2. A finite value has an integer numerator, a positive integer denominator
and, for zero, a separate sign. Decoding a nonfinite value has no rational
result. Converting a rational with a nonpositive denominator fails.

The test asks whether a raw byte denotes the expected class and exact value,
and whether an exact fraction produces an expected byte. Its independent
reference walks a grid in integer multiples of the smallest subnormal.
The step doubles at each exponent change after the first normal group.
Adjacent grid points determine the midpoint and the even endpoint, without
calling the implementation's decoder to choose an expected result.

Run the checked source and require a successful exit before accepting its
observations. The compiler must reject each invalid source for the intended
reason. The host is the maintained Idriç compiler with Chez. This test
observes the source types and exact conversion, leaving binary32 arithmetic
and backend ABI execution to separate qualification.

## Challenge the observer

Rebuilt the draft Prelude using the compiler from
`8ef3ac86496285210cf32b640c00bc6c0d491a53`. The checked runner matched
`expected`. Removing the sign of a negative fraction rounding to zero
preserved the old 34 lines and failed both new grids and the two targeted
underflow observations. Further isolated Prelude changes each failed at
least one new observation. They excluded a finite code, shifted a rounding
threshold, dropped the overflow sign, applied the zero flag to a nonzero
value, changed ties to round down, omitted two NaN magnitudes, or used
the wrong exponent bias. See [ai-ci #450](https://github.com/isomorphisms/ai-ci/issues/450).
