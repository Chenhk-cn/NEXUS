"""Search parameters data model."""

from dataclasses import dataclass, field


@dataclass
class SearchParams:
    """Parameters for a single search query."""
    target: str = ''
    reaction: str = ''
    quantity: str = 'SIG'

    def is_complete(self) -> bool:
        """Check if all required fields are filled."""
        return bool(self.target and self.reaction and self.quantity)

    def to_dict(self) -> dict:
        return {
            'target': self.target,
            'reaction': self.reaction,
            'quantity': self.quantity,
        }


@dataclass
class BatchSearchParams:
    """Parameters for a batch (multi-reaction) search."""
    reactions: list = field(default_factory=list)  # List of SearchParams.to_dict()
    library: str = 'ENDF/B-VIII.1'

    def add_reaction(self, target: str, reaction: str, quantity: str) -> bool:
        """Add a reaction, return False if duplicate."""
        new = {'target': target, 'reaction': reaction, 'quantity': quantity}
        for r in self.reactions:
            if r == new:
                return False
        self.reactions.append(new)
        return True

    def remove_reaction(self, index: int):
        """Remove a reaction by index."""
        if 0 <= index < len(self.reactions):
            self.reactions.pop(index)
