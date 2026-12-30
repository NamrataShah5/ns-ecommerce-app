"""Searching stores, using PostgreSQL.

Later this can move to OpenSearch (the search module). Only the inside of
search_stores would change, not the endpoint.
"""

from sqlalchemy import func, literal, or_, select
from sqlalchemy.orm import Session

from app.modules.stores.models import Store, StoreStatus

# How close a typo must be to a word in the store's name, from 0 to 1.
# 0.45 finds "peet" -> "Pet Shop" and "alise" -> "Alice's" (0.5), but not
# weak matches like "pt" -> "Pet Shop" (0.33).
TYPO_MATCH_THRESHOLD = 0.45


def search_stores(
    session: Session, query: str, limit: int, offset: int
) -> tuple[list[Store], bool]:
    """Verified stores matching the query, best match first.

    A store matches if the query's words are in its name or description
    (full-text, so "pets" also finds "pet"), or if the query is close to its
    name (typos and partial words). Names count more than descriptions.

    Returns one page of stores, and whether there are more after it.
    """
    # Applies to this transaction only.
    session.execute(
        select(
            func.set_config(
                "pg_trgm.word_similarity_threshold", str(TYPO_MATCH_THRESHOLD), True
            )
        )
    )

    words = func.websearch_to_tsquery("english", query)
    query_text = literal(query)
    score = func.ts_rank(Store.search_vector, words) + func.word_similarity(
        query_text, Store.name
    )

    stores = session.scalars(
        select(Store)
        .where(
            Store.status == StoreStatus.VERIFIED,
            or_(
                Store.search_vector.op("@@")(words),
                query_text.op("<%")(Store.name),  # close to the name, using the threshold
            ),
        )
        .order_by(score.desc(), Store.name, Store.id)
        .limit(limit + 1)  # one extra, to know if there is another page
        .offset(offset)
    ).all()
    return stores[:limit], len(stores) > limit
