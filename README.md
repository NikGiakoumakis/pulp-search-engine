# pulp-search-engine
Μηχανή αναζήτησης επιστημονικών δημοσιεύσεων βασισμένη σε ElasticSearch και Python. EOF

## Προαπαιτούμενα
* Docker & Docker Compose
* Python 3.10+

## Οδηγίες Εκτέλεσης

1. **Εκκίνηση Elasticsearch:**
   bash
   docker compose -f docker/docker-compose.yml up -d

 **Δημιουργία virtual environment & εγκατάσταση πακέτων:**
    python -m venv .venv
    source .venv/bin/activate   # σε Windows: .venv\Scripts\activate
    pip install -r requirements.txt

**Τοποθετήστε το αρχείο DIT-UoP publications.bib μέσα στον φάκελο data/ και τρέξτε:**
    python -m src.load_data

**Εκκίνηση γραφικού περιβάλλοντος:**
    streamlit run app.py
    Η εφαρμογή ανοίγει στο http://localhost:8501