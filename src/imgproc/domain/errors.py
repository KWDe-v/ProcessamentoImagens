"""Exceções de domínio explícitas do pipeline de processamento de imagens."""
from __future__ import annotations


class ImgprocError(Exception):
    """Erro base do domínio de processamento de imagens."""


class InvalidOperationError(ImgprocError):
    """Operação desconhecida ou com parâmetros inválidos."""


class UnsupportedBackendError(ImgprocError):
    """Backend de imagem solicitado não está disponível no ambiente."""


class JobNotFoundError(ImgprocError):
    """Job de processamento inexistente no store."""
