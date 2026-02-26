# Municipality Election Scraper (PS 2017)

## Overview

This tool scrapes official Czech parliamentary election results (PS 2017) for all municipalities listed on a given **ps32** page and exports a **single CSV** containing:

- `kod_obce`
- `nazev_obce`
- `volici_v_seznamu`
- `vydane_obalky`
- `platne_hlasy`
- one column per party (votes for each party in the municipality)

The scraper:
- loads the municipality listing page (`ps32`)
- discovers municipality detail pages (`ps311`)
- extracts data via semantic `<td headers="...">` selectors
- writes a unified CSV (core columns first, then party columns sorted alphabetically)

---

## Requirements

Install dependencies from the provided `requirements.txt`:

```
certifi==2026.1.4
charset-normalizer==3.4.4
idna==3.11
requests==2.32.5
urllib3==2.6.3
```

Install them using:

```bash
pip install -r requirements.txt
```

Python **3.13.6** (or 3.9+) is recommended.

---

## How to Run

The script requires **two arguments**:

1. URL to a *ps32* listing page  
2. Output CSV filename

### Windows (CMD / PowerShell)

```bash
python main.py "https://www.volby.cz/pls/ps2017nss/ps32?xjazyk=CZ&xkraj=1&xnumnuts=1100" "vysledky_praha.csv"
```

### macOS / Linux

```bash
python3 main.py "https://www.volby.cz/pls/ps2017nss/ps32?xjazyk=CZ&xkraj=1&xnumnuts=1100" "vysledky_praha.csv"
```

---

## Example Output

Console output example:

```
[RUN] loading municipalities from: https://www.volby.cz/...
[RUN] found: 57
[RUN] (1/57) https://www.volby.cz/.../ps311?...
[INFO] kod_obce: 500097
[INFO] nazev_obce: Praha 3
[INFO] volici_v_seznamu: 51837
[INFO] vydane_obalky: 32808
[INFO] platne_hlasy: 32571
[INFO] strany:
   1. Občanská demokratická strana: 5288
  15. Česká pirátská strana: 6069
  21. ANO 2011: 5792
  ...
[INFO] saved: /path/to/vysledky_praha.csv
[DONE] ok
```

---

## CSV Structure

- First the core columns:

```
kod_obce, nazev_obce, volici_v_seznamu, vydane_obalky, platne_hlasy
```

- Then **one column per party**, names sorted alphabetically.

Each **row represents one municipality**.

---

## Notes

- Summary data are extracted from `id="ps311_t1"` using:
  - `headers="sa2"` → Voliči v seznamu  
  - `headers="sa3"` → Vydané obálky  
  - `headers="sa6"` → Platné hlasy  

- Party votes are collected from both tables inside `div.t2_470`.

- Numeric values (e.g., `32 808`) are normalized by stripping NBSP and spaces.

---

## Troubleshooting

- **Zero municipalities found:** verify the URL is a valid *ps32* listing page.
- **HTTP errors:** the server may be temporarily unreachable.
- **CSV differences:** party columns vary by region; the output contains a unified set of all parties across all municipalities.
