from elasticsearch import helpers

from src.bib_parser import parse_bib_file
from src.es_client import INDEX_NAME
from src.indexer import create_index, index_documents


def import_bib(es, filepath):
    docs = parse_bib_file(filepath)
    return index_documents(es, docs)


def get_pub(es, doc_id):
    if not es.exists(index=INDEX_NAME, id=doc_id):
        return None
    res = es.get(index=INDEX_NAME, id=doc_id)
    return res["_source"]


def update_pub(es, doc):
    create_index(es)
    doc_id = doc["doi"] if doc.get("doi") else doc["id"]
    es.index(index=INDEX_NAME, id=doc_id, document=doc)
    es.indices.refresh(index=INDEX_NAME)
    return doc_id


def delete_pub(es, doc_id):
    if not es.exists(index=INDEX_NAME, id=doc_id):
        return False
    es.delete(index=INDEX_NAME, id=doc_id)
    es.indices.refresh(index=INDEX_NAME)
    return True


def delete_many(es, doc_ids):
    actions = []
    for doc_id in doc_ids:
        actions.append({
            "_op_type": "delete",
            "_index": INDEX_NAME,
            "_id": doc_id,
        })

    success, _ = helpers.bulk(es, actions, raise_on_error=False)
    es.indices.refresh(index=INDEX_NAME)
    return success