from django import template

register = template.Library()


@register.filter
def label(x, t):
    return t.get(x, x)


@register.simple_tag(takes_context=True)
def query(context, **changes):
    d = context["request"].GET.copy()
    d.update({})
    for k, v in changes.items():
        d[k] = v
    return d.urlencode()


@register.filter
def elapsed(value):
    if value is None or value == "":
        return "…"
    hours, rest = divmod(int(value), 3600)
    minutes, seconds = divmod(rest, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02}"
