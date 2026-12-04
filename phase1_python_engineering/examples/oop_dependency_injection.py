"""Small OOP and dependency-injection example using only the Python standard library."""

from typing import Protocol


class MessageStore(Protocol):
    def save(self, message: str) -> None: ...


class InMemoryMessageStore:
    def __init__(self) -> None:
        self.messages: list[str] = []

    def save(self, message: str) -> None:
        self.messages.append(message)


class NotificationService:
    """OOP: class owns a clear responsibility; DI: store is supplied from outside."""

    def __init__(self, store: MessageStore) -> None:
        self._store = store

    def notify(self, message: str) -> None:
        self._store.save(message.strip())


if __name__ == "__main__":
    store = InMemoryMessageStore()
    service = NotificationService(store)  # Dependency is injected at construction time.
    service.notify("  Phase 1 and 2 are ready.  ")
    print(store.messages)
