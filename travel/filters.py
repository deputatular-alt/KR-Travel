"""Query-parameter filtering helpers for the public catalog endpoints."""

from decimal import Decimal, InvalidOperation

from rest_framework.exceptions import ValidationError

from .models import Region


def _casefold_matches(values, needle):
    """Case-insensitive matching that works with Cyrillic on both SQLite and PostgreSQL.

    SQLite's LIKE/UPPER only fold ASCII characters, so database-level iexact
    cannot reliably compare Russian/Kyrgyz strings.
    """
    needle = needle.casefold()
    return [value for value in values if value.casefold() == needle]


def _filter_by_region(queryset, params):
    region = params.get('region', '').strip()
    if not region:
        return queryset
    if region.isdigit():
        return queryset.filter(region_id=int(region))
    names = Region.objects.values_list('name', flat=True).distinct()
    return queryset.filter(region__name__in=_casefold_matches(names, region))


def _parse_decimal(params, name):
    raw = params.get(name)
    if raw is None or raw == '':
        return None
    try:
        return Decimal(raw)
    except (InvalidOperation, TypeError, ValueError):
        raise ValidationError({name: 'Ожидается числовое значение.'})


def filter_tours(queryset, params):
    """Filter tours by region (name or id), difficulty, tags and price range."""
    queryset = _filter_by_region(queryset, params)

    difficulty = params.get('difficulty', '').strip()
    if difficulty:
        values = queryset.values_list('difficulty', flat=True).distinct()
        queryset = queryset.filter(difficulty__in=_casefold_matches(values, difficulty))

    tags = params.get('tags', '').strip()
    if tags:
        queryset = queryset.filter(tags__icontains=tags)

    min_price = _parse_decimal(params, 'min_price')
    max_price = _parse_decimal(params, 'max_price')
    if min_price is not None and max_price is not None and min_price > max_price:
        raise ValidationError({'min_price': 'min_price не может быть больше max_price.'})
    if min_price is not None:
        queryset = queryset.filter(price__gte=min_price)
    if max_price is not None:
        queryset = queryset.filter(price__lte=max_price)

    return queryset


def filter_destinations(queryset, params):
    """Filter destinations by region (name or id) and tags."""
    queryset = _filter_by_region(queryset, params)

    tags = params.get('tags', '').strip()
    if tags:
        queryset = queryset.filter(tags__icontains=tags)

    return queryset
