"""A tiny path router: ``/api/groups/{group_id:int}`` style patterns."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Pattern, Tuple

from ..errors import NotFound
from .http import MethodNotAllowed, Request, Response

Handler = Callable[[Request], Response]

_PARAM_RE = re.compile(r"\{([a-z_]+)(?::(int|str))?\}")
_CONVERTERS = {"int": (r"[0-9]+", int), "str": (r"[^/]+", str)}


@dataclass
class Route:
    method: str
    pattern: str
    regex: Pattern[str]
    converters: Dict[str, Callable[[str], Any]]
    handler: Handler


def _compile(pattern: str) -> Tuple[Pattern[str], Dict[str, Callable[[str], Any]]]:
    converters: Dict[str, Callable[[str], Any]] = {}
    regex = ""
    pos = 0
    for match in _PARAM_RE.finditer(pattern):
        regex += re.escape(pattern[pos:match.start()])
        name, kind = match.group(1), match.group(2) or "str"
        part, convert = _CONVERTERS[kind]
        regex += f"(?P<{name}>{part})"
        converters[name] = convert
        pos = match.end()
    regex += re.escape(pattern[pos:])
    return re.compile(f"^{regex}$"), converters


class Router:
    def __init__(self) -> None:
        self._routes: List[Route] = []

    def add(self, method: str, pattern: str, handler: Handler) -> None:
        regex, converters = _compile(pattern)
        self._routes.append(Route(method.upper(), pattern, regex, converters, handler))

    def route(self, method: str, pattern: str) -> Callable[[Handler], Handler]:
        def decorator(handler: Handler) -> Handler:
            self.add(method, pattern, handler)
            return handler
        return decorator

    def match(self, method: str, path: str) -> Tuple[Handler, Dict[str, Any]]:
        allowed = []
        for route in self._routes:
            found = route.regex.match(path)
            if not found:
                continue
            if route.method != method.upper():
                allowed.append(route.method)
                continue
            params = {k: route.converters[k](v) for k, v in found.groupdict().items()}
            return route.handler, params
        if allowed:
            raise MethodNotAllowed(
                f"{method} is not allowed here (allowed: {', '.join(sorted(set(allowed)))})"
            )
        raise NotFound(f"no route for {path}")

    @property
    def routes(self) -> List[Tuple[str, str]]:
        return [(r.method, r.pattern) for r in self._routes]
