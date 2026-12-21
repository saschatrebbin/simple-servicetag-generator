"""Public projections of the validated, in-memory spelling alphabets."""
import wordlists


def _summary(item):
    # Only expose contract fields, even if the internal model gains new fields.
    return dict(id=item.id, name=item.name, description=item.description,
                language=item.language, size=item.size, version=item.version,
                ascii_only=item.ascii_only, derived_from=item.derived_from)


def catalog_overview():
    ids = wordlists.available_wordlists()
    ordered = sorted(ids, key=lambda key: key != wordlists.DEFAULT_ID)
    data = [_summary(wordlists.get_wordlist(key)) for key in ordered]
    return data, dict(count=len(data), default=wordlists.DEFAULT_ID)


def catalog_detail(list_id):
    item = wordlists.get_wordlist(list_id.lower())
    if item is None:
        # Keep valid catalogue reads independent of Bottle during local checks.
        from errors import ApiError
        raise ApiError('not_found', 'Unknown word list.')
    data = [dict(symbol=entry.symbol, word=entry.word) for entry in item.entries]
    meta = _summary(item)
    meta.update(source=item.source, attribution=item.attribution,
                license=item.license, changes=item.changes)
    return data, meta
