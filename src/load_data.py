from src.bib_parser import parse_bib_file
from src.es_client import get_es_client
from src.indexer import index_documents


def main():
    docs = parse_bib_file("data/DIT-UoP publications.bib")  
    es = get_es_client()
    count = index_documents(es, docs)
    print("Περάστηκαν εγγραφές:", count)


if __name__ == "__main__":
    main()