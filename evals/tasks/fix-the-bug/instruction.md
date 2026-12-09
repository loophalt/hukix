Fix the bug in `calc.py`: `average([2, 4])` currently returns the wrong
result. It should return the arithmetic mean of the numbers (so
`average([2, 4])` is `3.0`). Calling `average([])` should raise
`ValueError`. Do not change the function's name or signature.
