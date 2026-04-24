"""Reusable pagination helper."""


def paginate(query, page, per_page):
    """Apply pagination to a SQLAlchemy query and return standardized response."""
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    return {
        "items": pagination.items,
        "total": pagination.total,
        "page": pagination.page,
        "per_page": pagination.per_page,
        "pages": pagination.pages,
    }
