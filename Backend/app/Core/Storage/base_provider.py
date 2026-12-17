# app/Core/Storage/base_provider.py
# Abstract storage provider interface.
from abc import ABC, abstractmethod
from typing import Optional


class BaseStorageProvider(ABC):
    @abstractmethod
    def url(self, key: str) -> str:
        """The public address a key has, or will have once saved."""

    @abstractmethod
    def key(self, url: str) -> Optional[str]:
        """The reverse of url(); None for an address that isn't ours."""

    @abstractmethod
    def save(self, *, key: str, content: bytes, content_type: str) -> str: ...

    @abstractmethod
    def delete(self, key: str) -> None: ...
