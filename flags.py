"""
Map national-team names to their flag emoji.

Most flags are derived from an ISO 3166-1 alpha-2 code by converting each letter
to a Regional Indicator Symbol. England/Scotland/Wales have no country code, so
they use the special subdivision flag emojis.
"""

# Subdivision flags that aren't derived from a 2-letter country code.
_SPECIAL = {
    "England": "🏴\U000E0067\U000E0062\U000E0065\U000E006E\U000E0067\U000E007F",
    "Scotland": "🏴\U000E0067\U000E0062\U000E0073\U000E0063\U000E0074\U000E007F",
    "Wales": "🏴\U000E0067\U000E0062\U000E0077\U000E006C\U000E0073\U000E007F",
}

# National team name (as it appears in TheSportsDB) -> ISO 3166-1 alpha-2.
_ISO = {
    "Argentina": "AR", "Australia": "AU", "Austria": "AT", "Belgium": "BE",
    "Bosnia-Herzegovina": "BA", "Brazil": "BR", "Cameroon": "CM", "Canada": "CA",
    "Chile": "CL", "Colombia": "CO", "Costa Rica": "CR", "Croatia": "HR",
    "Czech Republic": "CZ", "Czechia": "CZ", "Denmark": "DK", "Ecuador": "EC",
    "Egypt": "EG", "France": "FR", "Germany": "DE", "Ghana": "GH", "Greece": "GR",
    "Honduras": "HN", "Iceland": "IS", "Iran": "IR", "IR Iran": "IR", "Italy": "IT",
    "Ivory Coast": "CI", "Cote d'Ivoire": "CI", "Japan": "JP", "Mexico": "MX",
    "Morocco": "MA", "Netherlands": "NL", "New Zealand": "NZ", "Nigeria": "NG",
    "Norway": "NO", "Panama": "PA", "Paraguay": "PY", "Peru": "PE", "Poland": "PL",
    "Portugal": "PT", "Qatar": "QA", "Republic of Ireland": "IE", "Romania": "RO",
    "Russia": "RU", "Saudi Arabia": "SA", "Senegal": "SN", "Serbia": "RS",
    "Slovakia": "SK", "Slovenia": "SI", "South Africa": "ZA", "South Korea": "KR",
    "Korea Republic": "KR", "Spain": "ES", "Sweden": "SE", "Switzerland": "CH",
    "Tunisia": "TN", "Turkey": "TR", "Türkiye": "TR", "Ukraine": "UA",
    "United States": "US", "USA": "US", "Uruguay": "UY", "Wales": "GB",
    "Algeria": "DZ", "Congo DR": "CD", "DR Congo": "CD", "Jordan": "JO",
    "Uzbekistan": "UZ", "Cape Verde": "CV", "Curacao": "CW", "Haiti": "HT",
    "Jamaica": "JM", "New Caledonia": "NC", "Bolivia": "BO", "Venezuela": "VE",
}


def _iso_to_flag(code: str) -> str:
    return "".join(chr(0x1F1E6 + ord(c) - ord("A")) for c in code.upper())


def flag(name: str) -> str:
    """Return the flag emoji for a national team, or '' if unknown."""
    if not name:
        return ""
    if name in _SPECIAL:
        return _SPECIAL[name]
    code = _ISO.get(name) or _ISO.get(name.strip())
    return _iso_to_flag(code) if code else ""


def with_flag(name: str) -> str:
    """'Morocco' -> '🇲🇦 Morocco' (or just the name if no flag is known)."""
    f = flag(name)
    return f"{f} {name}" if f else name


if __name__ == "__main__":
    for n in ["Netherlands", "Morocco", "USA", "South Korea", "England", "Brazil", "Atlantis"]:
        print(f"{n!r:20} -> {with_flag(n)}")
