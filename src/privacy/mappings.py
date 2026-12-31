"""In-memory session mappings; never serialized or sent to the model."""
class PseudonymMappings:
    def __init__(self): self._forward, self._reverse = {}, {}
    def pseudonym(self, value, prefix="Value") -> str:
        if value in self._forward: return self._forward[value]
        token = f"{prefix}_{len(self._forward) + 1}"
        self._forward[value], self._reverse[token] = token, value
        return token
    def restore(self, text: str) -> str:
        for token, value in sorted(self._reverse.items(), key=lambda item: -len(item[0])): text = text.replace(token, str(value))
        return text
