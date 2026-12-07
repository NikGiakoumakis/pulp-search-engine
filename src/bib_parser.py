import bibtexparser 

def clean_text(value): #Removes {} from latex and temporary spaces  
    if not value:
        return ""
    text = value.replace("{", "").replace("}", "")
    return " ".join(text.split())

def parse_authors(authors_list): #Splits the authors into ' and ' also returns the list of authors
    if not authors_list:
        return ""
    washed = clean_text(authors_list)
    parts = washed.split(" and ")
    authors = []
    for clean in parts:
        name = clean.strip()
        if name:
            authors.append(name)
    return authors

def parse_year(year_str): #Converts the year into integer or None if not valid
    if not year_str:
        return None
    washed = clean_text(year_str)
    if washed.isdigit():
        return int(washed)
    return None

def parse_bib_file(filepath):
    
    with open(filepath, "r", encoding="utf-8") as bibfile:
        bib_database = bibtexparser.load(bibfile)


    docs = []
    for entry in bib_database.entries:
        venue = entry.get("booktitle") or entry.get("journal") or ""

        doc = {
            "id": entry.get("ID", "").strip(),
            "entry_type": entry.get("ENTRYTYPE", "").strip().lower(),
            "title": clean_text(entry.get("title", "")),
            "authors": parse_authors(entry.get("author", "")),
            "venue": clean_text(venue),
            "publisher": clean_text(entry.get("publisher", "")),
            "year": parse_year(entry.get("year")),
            "pages": clean_text(entry.get("pages", "")),
            "doi": clean_text(entry.get("doi", "")),
            "url": clean_text(entry.get("url", "")),
            "biburl": clean_text(entry.get("biburl", "")),
        }
        docs.append(doc)

    return docs


    