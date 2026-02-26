import csv, os, sys
import requests
from bs4 import BeautifulSoup as bs
from urllib.parse import urljoin, urlparse, parse_qs

BASE: str = "https://www.volby.cz/pls/ps2017nss/"  # join base for relative hrefs
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; scraping-edu; +https://example.com/bot-info)"}
BASE_COLS: list[str] = ["kod_obce", "nazev_obce", "volici_v_seznamu", "vydane_obalky", "platne_hlasy"]

def load_municipalities(ps32_url: str) -> list[str]:
    r = requests.get(ps32_url, headers=HEADERS, timeout=15); r.raise_for_status()  # fetch list page
    s = bs(r.text, "html.parser")  # parse
    hrefs: list[str] = []
    for td in s.find_all("td", class_="cislo"):  # links live in numeric cells
        a = td.find("a"); 
        if a and a.get("href"): hrefs.append(a["href"])  # collect relative hrefs
    return [urljoin(BASE, h) for h in hrefs]  # absolute ps311 URLs

def scrape_municipality(municipality_url: str) -> dict[str, int | str]:
    r = requests.get(municipality_url, headers=HEADERS, timeout=15); r.raise_for_status()  # fetch detail
    s = bs(r.text, "html.parser")

    def _parse_int(v: str) -> int:
        v = v.replace("\xa0", "").replace("&nbsp;", "").replace(" ", "")  # strip NBSP/space
        d = "".join(ch for ch in v if ch.isdigit())  # keep digits
        if not d: raise ValueError("Non-numeric cell")
        return int(d)

    def _code(u: str) -> str:
        q = parse_qs(urlparse(u).query)  # parse query
        if "xobec" not in q or not q["xobec"]: raise ValueError("Missing xobec in URL")
        return q["xobec"][0]

    def _name(soup: bs) -> str:
        for h3 in soup.find_all("h3"):
            t = h3.get_text(strip=True)
            if t.startswith("Obec:"):
                name = t.split(":", 1)[1].strip()
                if name: return name
        raise ValueError("Municipality name not found")

    def _td_num(soup: bs, headers_id: str) -> int:
        tbl = soup.find("table", id="ps311_t1")
        if not tbl: raise ValueError("Table ps311_t1 not found")
        td = tbl.find("td", attrs={"headers": headers_id})
        if not td: raise ValueError(f"Cell headers='{headers_id}' not found")
        return _parse_int(td.get_text(strip=True))

    def _parties(soup: bs) -> tuple[list[tuple[int, str, int]], dict[str, int]]:
        rows: list[tuple[int, str, int]] = []
        for box in soup.find_all("div", class_="t2_470"):  # both parts
            tbl = box.find("table"); 
            if not tbl: continue
            for tr in tbl.find_all("tr"):
                tds = tr.find_all("td")
                if len(tds) < 3: continue
                if any("hidden_td" in (td.get("class") or []) for td in tds): continue  # skip placeholders
                name = tds[1].get_text(strip=True); votes_t = tds[2].get_text(strip=True)
                if not name or name == "-": continue
                num = _parse_int(tds[0].get_text(strip=True)); votes = _parse_int(votes_t)
                rows.append((num, name, votes))
        rows.sort(key=lambda x: (x[0] is None, x[0]))  # order by list number
        return rows, {n: v for _, n, v in rows}

    kod = _code(municipality_url); print(f"[INFO] kod_obce: {kod}")
    name = _name(s); print(f"[INFO] nazev_obce: {name}")
    voters = _td_num(s, "sa2"); print(f"[INFO] volici_v_seznamu: {voters}")
    issued = _td_num(s, "sa3"); print(f"[INFO] vydane_obalky: {issued}")
    valid = _td_num(s, "sa6"); print(f"[INFO] platne_hlasy: {valid}")
    party_rows, party_map = _parties(s); print("[INFO] strany:")
    for num, n, v in party_rows: print(f"  {num:>2}. {n}: {v}")

    result: dict[str, int | str] = {  # merge core + parties
        "kod_obce": kod, "nazev_obce": name,
        "volici_v_seznamu": voters, "vydane_obalky": issued, "platne_hlasy": valid
    }
    result.update(party_map)
    return result

def write_results_to_csv(output_csv: str, results: list[dict[str, int | str]]) -> str:
    all_keys: set[str] = set()
    for r in results: all_keys.update(r.keys())  # union of columns
    fieldnames: list[str] = BASE_COLS + sorted(k for k in all_keys if k not in BASE_COLS)  # core first
    with open(output_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames); w.writeheader()
        for r in results: w.writerow(r)
    print(f"[INFO] saved: {os.path.abspath(output_csv)}")
    return os.path.abspath(output_csv)

def main() -> None:
    if len(sys.argv) != 3:
        print("Usage: python script.py <ps32_URL> <output_csv>"); sys.exit(1)  # need 2 args
    ps32_url, output_csv = sys.argv[1], sys.argv[2]  # read args
    print(f"[RUN] loading municipalities from: {ps32_url}")
    municipalities = load_municipalities(ps32_url); print(f"[RUN] found: {len(municipalities)}")
    results: list[dict[str, int | str]] = []
    for i, m_url in enumerate(municipalities, 1):
        print(f"[RUN] ({i}/{len(municipalities)}) {m_url}")
        try:
            results.append(scrape_municipality(m_url))
        except Exception as e:
            print(f"[WARN] failed: {m_url} -> {e}")
    if not results: print("[ERROR] no data"); sys.exit(2)
    write_results_to_csv(output_csv, results); print("[DONE] ok")

if __name__ == "__main__":
    main()