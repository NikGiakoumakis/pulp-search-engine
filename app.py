#PULP grafiko perivalon (Streamlit)
#ektelesi apo ton arxiko fakelo tou project:  streamlit run app.py
#
#to Streamlit ksanatrexei olo to arxeio apo tin arxi se kathe energeia tou xrhsth
#oti prepei na thimatai h efarmogi anamesa sta klik mpainei sto st.session_state\

import html
import os
import tempfile

import pandas as pd
import streamlit as st

from src.crud import delete_many, import_bib
from src.es_client import INDEX_NAME, get_es_client
from src.search import search_advanced, search_text, similar

st.set_page_config(page_title="PULP", layout="wide")

#epiloges formas
FIELDS = {"Τίτλος": "title", "Συγγραφείς": "authors", "Συνέδριο / Περιοδικό": "venue",
          "DOI": "doi", "biburl": "biburl"}
MODES = {"Οποιαδήποτε λέξη": "words", "Όλες οι λέξεις": "all", "Ακριβής φράση": "phrase"}
OPS = {"ΚΑΙ": "AND", "Ή": "OR", "ΟΧΙ": "NOT"}
YEAR_OPS = {"Οποιοδήποτε": None, "Πριν από (<)": "<", "Έως και (≤)": "<=",
            "Ακριβώς (=)": "=", "Από και μετά (≥)": ">=", "Μετά από (>)": ">",
            "Μεταξύ": "between"}

EXAMPLES = [
    ("wireless fading", "Vector space: οποιαδήποτε λέξη, ταξινόμηση κατά BM25"),
    ('"information filtering"', "Φράση: οι λέξεις δίπλα-δίπλα, με αυτή τη σειρά"),
    ("optical AND (wireless OR satellite)", "Boolean με παρενθέσεις"),
    ("learning NOT deep", "Boolean με NOT"),
    ("authors:Tryfonopoulos", "Αναζήτηση σε συγκεκριμένο πεδίο"),
    ("authors:Tryfonopoulos AND year:>=2020", "Συγγραφέας και έτος μαζί"),
    ("networks AND year:[2015 TO 2020]", "Εύρος ετών (και τα δύο άκρα μέσα)"),
    ('title:"machine learning" AND year:<2016', "Φράση στον τίτλο, πριν το 2016"),
    ("venue:SIGIR", "Αναζήτηση στο συνέδριο / περιοδικό"),
]


@st.cache_resource
def get_es():   #mia sundesi me to ES gia oli tin efarmogh 
    return get_es_client()


es = get_es()


#voithitikes sinartiseis emfanishs

def authors_text(source):   #oi suggrafeis ws keimeno. se liges egrafes to pedio einai keno h string
    authors = source.get("authors") or []
    return ", ".join(authors) if isinstance(authors, list) else str(authors)


def link(url, text=None):   #HTML link pou anoigei se nea kartela
    return (f'<a href="{html.escape(url, quote=True)}" target="_blank">'
            f'{html.escape(text or url)}</a>')


def show_details(source):   #ola ta pedia mias dimosieushs
    rows = [
        ("Τίτλος", html.escape(source.get("title", ""))),
        ("Συγγραφείς", html.escape(authors_text(source))),
        ("Συνέδριο / Περιοδικό", html.escape(source.get("venue", ""))),
        ("Έτος", source.get("year") or ""),
        ("Είδος", html.escape(source.get("entry_type", ""))),
        ("Σελίδες", html.escape(source.get("pages", ""))),
        ("Εκδότης", html.escape(source.get("publisher", ""))),
    ]
    if source.get("doi"):
        rows.append(("DOI", link("https://doi.org/" + source["doi"], source["doi"])))
    if source.get("url"):
        rows.append(("URL", link(source["url"])))
    if source.get("biburl"):
        rows.append(("biburl", link(source["biburl"])))
    for label, value in rows:
        if value:
            st.markdown(f"**{label}:** {value}", unsafe_allow_html=True)


def show_results(results, prefix):  #lista apotelesmatwn me score
    if not results:
        st.info("Δεν βρέθηκαν δημοσιεύσεις.")
        return
    st.caption(f"{len(results)} αποτελέσματα, από το πιο σχετικό στο λιγότερο σχετικό")

    for i, r in enumerate(results, 1):
        source, hl = r["source"], r["highlight"]

        #titlos me tis lekseis pou tairiaksan na ginontai highlighted
        title = hl.get("title", [html.escape(source.get("title", ""))])[0]
        st.markdown(f"**{i}. {title}**", unsafe_allow_html=True)

        meta = (f"Σκορ: <b>{r['score']:.2f}</b> · {html.escape(authors_text(source))}"
                f" · {html.escape(source.get('venue', ''))} · {source.get('year') or ''}")
        st.markdown(f"<small>{meta}</small>", unsafe_allow_html=True)

        #apospasma: ta kommatia apo suggraffeis/venue pou periexoun tis lekseis tou erwtimatos
        snippet = " … ".join(hl.get("authors", []) + hl.get("venue", []))
        if snippet:
            st.markdown(f"<small>Απόσπασμα: {snippet}</small>", unsafe_allow_html=True)

        with st.expander("Λεπτομέρειες"):
            show_details(source)
            if st.button("Βρες σχετικές δημοσιεύσεις", key=f"{prefix}-sim-{r['id']}"):
                st.session_state["similar_id"] = r["id"]
                st.session_state["similar_title"] = source.get("title", "")
                st.rerun()


def safe(func, *args, **kwargs):    #trexei mia anazitisi k tupwnei mhnuma anti na skasei h selida
    try:
        return func(*args, **kwargs)
    except Exception as e:
        st.error(f"Σφάλμα επικοινωνίας με το Elasticsearch: {e}")
        return []


#epikefalida: titlos, top-k kai plithos dhmosieusewn

col_title, col_k, col_count = st.columns([4, 1, 1])
col_title.title("PULP: αναζήτηση δημοσιεύσεων")
col_title.caption("PUblication Lookup Platform")
k = col_k.number_input("Top-K αποτελέσματα", min_value=1, max_value=500, value=10)
try:
    col_count.metric("Δημοσιεύσεις", es.count(index=INDEX_NAME)["count"])
except Exception:
    col_count.warning("Το Elasticsearch δεν απαντά.")

#sxetikes dimosieuseis

if "similar_id" in st.session_state:
    st.subheader(f"Σχετικές με: {st.session_state['similar_title']}")
    if st.button("Κλείσιμο σχετικών"):
        del st.session_state["similar_id"]
        st.rerun()
    show_results(safe(similar, es, st.session_state["similar_id"], k), "sim")
    st.divider()

tab_simple, tab_adv, tab_manage, tab_help = st.tabs(
    ["Αναζήτηση", "Σύνθετη αναζήτηση", "Διαχείριση", "Παραδείγματα"])

#apli anazitisi

with tab_simple:
    q = st.text_input("Ερώτημα", key="q_simple",
                      placeholder='π.χ. "information filtering" AND year:>=2010')
    st.caption('Υποστηρίζονται AND, OR, NOT, παρενθέσεις, "φράσεις" και πεδίο:τιμή '
               "(title, authors, venue, year). Δείτε την καρτέλα Παραδείγματα.")
    if q.strip():
        show_results(safe(search_text, es, q, k), "simple")

#sintheti anazitisi

with tab_adv:
    st.caption("Όλες οι γραμμές «ΚΑΙ» πρέπει να ισχύουν, από τις «Ή» αρκεί μία, "
               "οι «ΟΧΙ» αποκλείονται.")
    if "n_rows" not in st.session_state:
        st.session_state["n_rows"] = 1

    conditions = []
    for i in range(st.session_state["n_rows"]):
        c1, c2, c3, c4 = st.columns([1, 2, 2, 4])
        op = c1.selectbox("Τελεστής", list(OPS), key=f"op{i}")
        field = c2.selectbox("Πεδίο", list(FIELDS), key=f"field{i}")
        mode = c3.selectbox("Τρόπος", list(MODES), key=f"mode{i}")
        value = c4.text_input("Τιμή", key=f"value{i}")
        conditions.append({"op": OPS[op], "field": FIELDS[field],
                           "mode": MODES[mode], "value": value})

    b1, b2, _ = st.columns([1, 1, 4])
    if b1.button("+ Συνθήκη"):
        st.session_state["n_rows"] += 1
        st.rerun()
    if b2.button("− Συνθήκη", disabled=st.session_state["n_rows"] == 1):
        st.session_state["n_rows"] -= 1
        st.rerun()

    y1, y2, y3 = st.columns(3)
    year_op = YEAR_OPS[y1.selectbox("Έτος", list(YEAR_OPS), key="year_op")]
    year = y2.number_input("Έτος", 1950, 2100, 2016, key="year",
                           disabled=year_op is None)
    year_to = y3.number_input("Έως έτος (για «Μεταξύ»)", 1950, 2100, 2020, key="year_to",
                              disabled=year_op != "between")

    #to koumpi einai True mono sto click, opote kratame sto session_stare oti o xrhsths ekane anazitisi, gia na menoun ta apotelesmata se epomena click
    if st.button("Αναζήτηση", type="primary", key="adv_go"):
        st.session_state["adv_active"] = True
    if st.session_state.get("adv_active"):
        show_results(safe(search_advanced, es, conditions, year_op, year, year_to, k), "adv")

#diaxeirisi: eisagwgh kai diagrafi

with tab_manage:
    if "message" in st.session_state:          #mhnuma apo tin proigoumeni energeia
        st.success(st.session_state.pop("message"))

    st.subheader("Εισαγωγή από αρχείο .bib")
    st.caption("Αν μια δημοσίευση υπάρχει ήδη (ίδιο DOI), τα στοιχεία της ενημερώνονται.")
    uploaded = st.file_uploader("Αρχείο .bib", type=["bib"])
    if uploaded is not None and st.button("Εισαγωγή", type="primary"):
        #to import_bib thelei diadromi arxeiou opote to apothikevoume prwsorina ston disko
        with tempfile.NamedTemporaryFile(delete=False, suffix=".bib") as tmp:
            tmp.write(uploaded.getvalue())
        try:
            count = import_bib(es, tmp.name)
            st.session_state["message"] = f"Εισήχθησαν ή ενημερώθηκαν {count} δημοσιεύσεις."
        except Exception as e:
            st.error(f"Η εισαγωγή απέτυχε: {e}")
        finally:
            os.remove(tmp.name)
        if "message" in st.session_state:
            st.rerun()

    st.divider()
    st.subheader("Διαγραφή δημοσιεύσεων")
    flt = st.text_input("Βρείτε τις δημοσιεύσεις που θέλετε να διαγράψετε", key="del_q",
                        placeholder="π.χ. authors:Tryfonopoulos AND year:2020")
    if flt.strip():
        found = safe(search_text, es, flt, 100)
        st.caption(f"{len(found)} δημοσιεύσεις (έως 100). Τσεκάρετε όσες θέλετε να διαγραφούν.")
        table = pd.DataFrame([{
            "Διαγραφή": False,
            "Τίτλος": r["source"].get("title", ""),
            "Έτος": r["source"].get("year"),
            "id": r["id"],
        } for r in found])
        if not table.empty:
            edited = st.data_editor(table, hide_index=True, key=f"del_table_{flt}",
                                    disabled=["Τίτλος", "Έτος", "id"],
                                    use_container_width=True)
            selected = edited.loc[edited["Διαγραφή"], "id"].tolist()
            if st.button(f"Διαγραφή επιλεγμένων ({len(selected)})", type="primary",
                         disabled=not selected):
                deleted = delete_many(es, selected)
                st.session_state["message"] = f"Διαγράφηκαν {deleted} δημοσιεύσεις."
                st.rerun()

#paradeigmata erwthmatwn

with tab_help:
    st.subheader("Παραδείγματα για την απλή αναζήτηση")
    st.table(pd.DataFrame(EXAMPLES, columns=["Ερώτημα", "Τι κάνει"]))
    st.markdown(
        "- **Χωρίς τελεστές** (π.χ. `wireless fading`): αρκεί οποιαδήποτε λέξη, "
        "και όσο περισσότερες ταιριάζουν τόσο ψηλότερα βγαίνει (BM25).\n"
        "- **Πεδία:** `title`, `authors`, `venue`, `year`, `doi`, `biburl`.\n"
        "- **Έτος:** `year:2020`, `year:<2016`, `year:>=2018`, `year:[2010 TO 2015]`.\n"
        "- **Σύνθετη αναζήτηση:** η ίδια λογική με φόρμα, χωρίς σύνταξη.\n"
        "- **Σχετικές δημοσιεύσεις:** ανοίξτε τις «Λεπτομέρειες» ενός αποτελέσματος.")
