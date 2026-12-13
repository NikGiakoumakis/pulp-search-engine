from elasticsearch import BadRequestError

from src.es_client import INDEX_NAME

TEXT_FIELDS = ["title^2", "authors", "venue"]   #pedia keimenou gia apli anazitisi. To title^2 dinei diplo varos ston titlo

#Highlight: oi lekseis pou tairiaksan mpainoun mesa sto <mark> </mark>
HIGHLIGHT = {
    "pre_tags": ["<mark>"],
    "post_tags": ["</mark>"],   #oi lekseis pou tairiaksan mpainoun mesa sto <mark> </mark>
    "encoder": "html",   #kanei to keimeno asfales
    "fields": {
        "title": {"number_of_fragments": 0},   #epistrefei olokliro ton titlo
        "authors": {},
        "venue": {},
    },
}


def _run(es, query, k):     #stelnei ena erwthma sto ES k epistrefei ta top k se apli morfi 
    response = es.search(index=INDEX_NAME, query=query, size=k, highlight=HIGHLIGHT)
    results = []
    for hit in response["hits"]["hits"]:
        results.append({
            "id": hit["_id"],                         #to kleidi tis dimosieushs
            "score": hit["_score"],                   #score sxetikotitas
            "source": hit["_source"],                 #ta pedia tis dimosieushs
            "highlight": hit.get("highlight", {}),    #highlighted parts
        })
    return results


def search_text(es, text, k=10):    #apli anazitisi me sintaksi query_string
    query = {"query_string": {"query": text, "fields": TEXT_FIELDS}}
    try:
        return _run(es, query, k)
    except BadRequestError:     #lathos sintaksi
        fallback = {"simple_query_string": {"query": text, "fields": TEXT_FIELDS}}  #ksanapsaxnoume me to simple_query_string
        return _run(es, fallback, k)


def search_advanced(es, conditions, year_op=None, year=None, year_to=None, k=10):   #suntheth anazitisi, dimiourgia formas
    must, should, must_not, filters = [], [], [], []

    for c in conditions:
        value = c["value"].strip()
        if not value:
            continue  #keni grammi tis formas

        #tropos anazitisis mesa sto pedio
        if c["mode"] == "phrase":
            clause = {"match_phrase": {c["field"]: value}}      #akrivis frasi
        elif c["mode"] == "all":
            clause = {"match": {c["field"]: {"query": value, "operator": "and"}}}  #oles oi lekseis
        else:
            clause = {"match": {c["field"]: value}}   #opoiadipote leksi

        #boolean telestis, se poio kouti tou bool mpainei
        if c["op"] == "AND":
            must.append(clause)
        elif c["op"] == "OR":
            should.append(clause)
        else:
            must_not.append(clause)

    #to etos mpainei sto filter k etsi den allazei to score
    range_ops = {"<": "lt", "<=": "lte", ">": "gt", ">=": "gte"}
    if year_op == "=":
        filters.append({"term": {"year": year}})
    elif year_op in range_ops:
        filters.append({"range": {"year": {range_ops[year_op]: year}}})
    elif year_op == "between":
        filters.append({"range": {"year": {"gte": year, "lte": year_to}}})

    #xwris lekseis px mono etos
    if not must and not should:
        must.append({"match_all": {}})

    query = {"bool": {"must": must, "should": should,
                      "must_not": must_not, "filter": filters}}
    if should:
        query["bool"]["minimum_should_match"] = 1  #toulaxiston ena apo ta or
    return _run(es, query, k)


def similar(es, doc_id, k=10):  #top k dimosieuseis sxetikes me ti doc_id me vasi title k venue
    like = [{"_index": INDEX_NAME, "_id": doc_id}]
    query = {"bool": {"should": [
        {"more_like_this": {"fields": ["title"], "like": like,
                            "min_term_freq": 1, "min_doc_freq": 1, "boost": 3}},
        {"more_like_this": {"fields": ["venue"], "like": like,
                            "min_term_freq": 1, "min_doc_freq": 1}},
    ]}}
    return _run(es, query, k)
