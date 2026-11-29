from .models import Review, ReviewStatus


def ratings_for(org, book_ids=None):
    """Tasdiqlangan sharhlar bo'yicha o'rtacha baho (har mezon alohida)."""
    qs = Review.objects.filter(org=org, status=ReviewStatus.APPROVED)
    if book_ids is not None:
        qs = qs.filter(book_id__in=list(book_ids))
    acc = {}
    for book_id, scores in qs.values_list("book_id", "scores"):
        a = acc.setdefault(book_id, [0, [0] * 5])
        a[0] += 1
        for i, s in enumerate(scores[:5]):
            a[1][i] += s
    out = {}
    for book_id, (n, sums) in acc.items():
        crit = [round(s / n, 2) for s in sums]
        out[book_id] = {"n": n, "avg": round(sum(crit) / 5, 2), "criteria": crit}
    return out
