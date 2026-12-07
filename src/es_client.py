from elasticsearch import Elasticsearch

INDEX_NAME = "pulp_publication" #We keep the name of the indexer so we dont have to write it in every file.

def get_es_client(): #Open and return connection with ElasticSearch .
    return Elasticsearch("http://localhost:9200")