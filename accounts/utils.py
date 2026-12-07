from django.core.paginator import Paginator


def paginate(request, items, per_page=10):
    """Return (page, querystring_without_page) for use with partials/pagination.html."""
    page = Paginator(items, per_page).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)
    return page, params.urlencode()