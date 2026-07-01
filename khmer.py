"""
Khmer localization helpers: numerals, dates, and football round names.

These are hand-written (not machine-translated) so they are accurate and
consistent. Proper nouns (team names, venues) are left in their original form.
"""

_KM_DIGITS = str.maketrans("0123456789", "០១២៣៤៥៦៧៨៩")

_KM_WEEKDAY = {
    0: "ច័ន្ទ", 1: "អង្គារ", 2: "ពុធ", 3: "ព្រហស្បតិ៍",
    4: "សុក្រ", 5: "សៅរ៍", 6: "អាទិត្យ",
}

_KM_MONTH = {
    1: "មករា", 2: "កុម្ភៈ", 3: "មីនា", 4: "មេសា", 5: "ឧសភា", 6: "មិថុនា",
    7: "កក្កដា", 8: "សីហា", 9: "កញ្ញា", 10: "តុលា", 11: "វិច្ឆិកា", 12: "ធ្នូ",
}

# Maps the English round names produced by fifa_matches.round_name() to Khmer.
KM_ROUND = {
    "Round of 32": "វគ្គ ៣២ ក្រុម",
    "Round of 16": "វគ្គ ១៦ ក្រុម",
    "Quarter-final": "វគ្គ ៨ ក្រុមចុងក្រោយ",
    "Semi-final": "វគ្គពាក់កណ្ដាលផ្ដាច់ព្រ័ត្រ",
    "Third-place play-off": "ប្រកួតយកលំដាប់ទី ៣",
    "Final": "វគ្គផ្ដាច់ព្រ័ត្រ",
}


def km_num(value) -> str:
    """Convert ASCII digits in a value to Khmer numerals."""
    return str(value).translate(_KM_DIGITS)


def km_date(dt) -> str:
    """e.g. 'ថ្ងៃអង្គារ ទី៣០ ខែមិថុនា ឆ្នាំ២០២៦'."""
    return (
        f"ថ្ងៃ{_KM_WEEKDAY[dt.weekday()]} "
        f"ទី{km_num(dt.day)} ខែ{_KM_MONTH[dt.month]} ឆ្នាំ{km_num(dt.year)}"
    )


def km_date_short(dt) -> str:
    """e.g. 'អង្គារ ៣០ មិថុនា' — compact for fixture lines."""
    return f"{_KM_WEEKDAY[dt.weekday()]} {km_num(dt.day)} {_KM_MONTH[dt.month]}"


def km_time(dt) -> str:
    """24h kickoff time in Khmer numerals, e.g. 'ម៉ោង ០០:០០'."""
    return "ម៉ោង " + km_num(dt.strftime("%H:%M"))


def km_round(english_round: str) -> str:
    """Khmer name for a round; falls back to a group-stage phrasing."""
    if not english_round:
        return ""
    if english_round in KM_ROUND:
        return KM_ROUND[english_round]
    if english_round.startswith("Group Stage"):
        # English looks like 'Group Stage · Matchday 2'
        n = english_round.split()[-1]
        return f"វគ្គជម្រុះ · ថ្ងៃប្រកួតទី {km_num(n)}"
    return english_round
