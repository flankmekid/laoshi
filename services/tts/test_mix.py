"""Quick local check for the mixed-language splitter (no model downloads needed)."""

from mix import split_by_language


def main() -> None:
    cases = {
        "你好": [("zh", "你好")],
        "Hello world": [("en", "Hello world")],
        "你好! Let's try a few words together.": [
            ("zh", "你好! "),
            ("en", "Let's try a few words together."),
        ],
        "I love 你好": [("en", "I love "), ("zh", "你好")],
        "今天 we will practise 买东西。": [
            ("zh", "今天 "),
            ("en", "we will practise "),
            ("zh", "买东西。"),
        ],
        "。，": [],
    }
    for text, expected in cases.items():
        actual = split_by_language(text)
        assert actual == expected, (text, actual, expected)
    print("split_by_language: all checks passed")


if __name__ == "__main__":
    main()
