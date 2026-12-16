# Auditora externa (ADR-0013). A mesma imagem roda a Auditora e o proxy de saída.
# Versão exata + digest: a imagem não muda por baixo sem uma decisão.
FROM python:3.12.16-slim-trixie@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PYTHONPATH=/app/src
# Correções de segurança do Debian (glibc, openssl) que a base travada ainda não traz.
# Sai quando o digest da base já vier corrigido.
RUN apt-get update && apt-get upgrade -y --no-install-recommends && rm -rf /var/lib/apt/lists/*
RUN useradd --create-home --uid 10001 auditora
WORKDIR /app
# Versão e hash travados: um pacote adulterado no PyPI tem outro hash e a instalação falha.
COPY requirements.txt ./
RUN pip install --require-hashes -r requirements.txt
# O pip só serve para construir; sai da imagem final (menos pacote com CVE).
RUN python -m pip uninstall -y pip
COPY src ./src
USER auditora
ENTRYPOINT ["python", "-m", "auditora"]
# Sem CMD: "docker compose run auditora" audita; use --simular para só estimar (docs/auditora.md).
