from elasticsearch import helpers

from src.es_client import INDEX_NAME


def create_index(es):
   #In this file we prepare the clean data from the bib files to
   #prepare them for ElasticSearch to be saved and indexed for search
   
    if es.indices.exists(index=INDEX_NAME): #Only create index if it doenst exist already
        return

    #We prepare the mapping of the data
    mapping = {
        "properties": {
            "id": {"type": "keyword"}, 
            "entry_type": {"type": "keyword"},
            "title": {"type": "text", "analyzer": "english"},
            "authors": {"type": "text", "analyzer": "standard"},
            "venue": {"type": "text", "analyzer": "english"},
            "publisher": {"type": "keyword"},
            "year": {"type": "integer"},
            "pages": {"type": "keyword"},
            "doi": {"type": "keyword"},
            "url": {"type": "keyword"},
            "biburl": {"type": "keyword"},
        }
    }

    es.indices.create(index=INDEX_NAME, mappings=mapping)


def index_documents(es, docs):

    create_index(es)
   
    actions = []
    for doc in docs:
        doc_id = doc["doi"] if doc.get("doi") else doc["id"] #Checking for duplicate ids


        action = {
            "_index": INDEX_NAME, #Where it goes ("pulp_publication")
            "_id": doc_id, #Unique id for the record
            "_source": doc, #The data for the publication
        }
        actions.append(action)

    success, _ = helpers.bulk(es, actions) #Sedns the data in bulk and returns how many records were passed successfully.
    es.indices.refresh(index=INDEX_NAME) #Refresh the index quickly so they show on the search
    return success




    