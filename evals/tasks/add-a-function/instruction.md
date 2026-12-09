Add a function `word_count(text)` to `textutils.py`. It returns a dict
mapping each word in `text` to how many times it appears. Words are
separated by whitespace, comparison is case-insensitive (keys are
lowercase), and punctuation attached to a word is not part of the word
(so `"Hello, hello!"` gives `{"hello": 2}`). An empty string returns
an empty dict. Keep the existing `slugify` function working.
