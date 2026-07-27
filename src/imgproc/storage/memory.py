"""Armazenamento de bytes de imagem em memória, seguro para uso concorrente.

Adequado para desenvolvimento e testes. Em produção seria substituído por um
backend persistente (por exemplo, disco ou um object store), respeitando o mesmo
protocolo :class:`Storage`.
"""
from __future__ import annotations

import threading
import uuid
from typing import Protocol, runtime_checkable

from imgproc.domain.errors import ImgprocError


@runtime_checkable
class Storage(Protocol):
    """Contrato mínimo para armazenar e recuperar bytes por chave."""

    def put(self, data: bytes) -> str:
        """Armazena ``data`` e devolve uma chave para recuperação."""
        ...

    def get(self, key: str) -> bytes:
        """Recupera os bytes associados a ``key``."""
        ...

    def exists(self, key: str) -> bool:
        """Indica se ``key`` existe no store."""
        ...

    def delete(self, key: str) -> None:
        """Remove ``key`` do store, se existir."""
        ...


class InMemoryStorage:
    """Implementação de :class:`Storage` baseada em dicionário protegido por lock."""

    def __init__(self) -> None:
        self._items: dict[str, bytes] = {}
        self._lock = threading.Lock()

    def put(self, data: bytes) -> str:
        """Armazena ``data`` sob uma chave nova e a devolve."""
        key = uuid.uuid4().hex
        with self._lock:
            self._items[key] = bytes(data)
        return key

    def get(self, key: str) -> bytes:
        """Recupera os bytes de ``key`` ou levanta :class:`ImgprocError`."""
        with self._lock:
            try:
                return self._items[key]
            except KeyError as exc:
                raise ImgprocError(f"objeto inexistente: {key}") from exc

    def exists(self, key: str) -> bool:
        """Indica se ``key`` existe no store."""
        with self._lock:
            return key in self._items

    def delete(self, key: str) -> None:
        """Remove ``key`` do store, ignorando ausência."""
        with self._lock:
            self._items.pop(key, None)


_default_storage = InMemoryStorage()


def get_storage() -> Storage:
    """Devolve o store de imagens compartilhado pelo processo."""
    return _default_storage
