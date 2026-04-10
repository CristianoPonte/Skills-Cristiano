#!/usr/bin/env python3
"""
process_batch.py — VDE Concursos PDF Assembly
Lê /tmp/batch_config.json, aplica capa nos documentos e faz upload para o Drive.

Suporta dois tipos de documento:
  - Google Docs nativos  (mimeType: application/vnd.google-apps.document)
  - Arquivos Word .docx  (convertidos via Drive API: download → GDoc → export PDF)

Configuração esperada em batch_config.json:
{
  "capa_id":                 "ID do PDF de capa (ou null para busca automática)",
  "capa_fallback_folder_id": "ID da pasta FINALIZADO (buscada se capa_id for null)",
  "versao_final_id":         "ID da pasta VERSÃO FINAL",
  "existing_files":          ["nomes.pdf", "já existentes"],
  "docs": [
    {
      "id":       "DOC_ID",
      "name":     "Nome do documento",
      "mimeType": "application/vnd.google-apps.document"
    }
  ]
}
"""

import atexit
import json
import re
import signal
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

# ---------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------

CONFIG_PATH = Path("/tmp/batch_config.json")
TEMP_DIR    = Path(tempfile.mkdtemp(prefix="vde_pdf_"))
MAX_WORKERS = 3

MIME_GDOC = "application/vnd.google-apps.document"
MIME_DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

# ---------------------------------------------------------------------------
# Limpeza de docs temporários do Drive (resistente a crash / Ctrl-C)
# ---------------------------------------------------------------------------

_temp_docs: set[str] = set()
_temp_docs_lock = threading.Lock()
_print_lock     = threading.Lock()


def _register_temp_doc(doc_id: str):
    with _temp_docs_lock:
        _temp_docs.add(doc_id)


def _unregister_temp_doc(doc_id: str):
    with _temp_docs_lock:
        _temp_docs.discard(doc_id)


def _purge_temp_docs():
    """Remove do Drive todos os docs temporários ainda registrados."""
    with _temp_docs_lock:
        ids = list(_temp_docs)
    for doc_id in ids:
        try:
            subprocess.run(
                ["gws", "drive", "files", "delete",
                 "--params", json.dumps({"fileId": doc_id, "supportsAllDrives": True})],
                capture_output=True, timeout=15,
            )
        except Exception:
            pass
    with _temp_docs_lock:
        _temp_docs.clear()


atexit.register(_purge_temp_docs)


def _sig_handler(sig, frame):
    log(f"\n⚠️  Interrompido (sinal {sig}). Limpando docs temporários do Drive…")
    _purge_temp_docs()
    sys.exit(1)


signal.signal(signal.SIGTERM, _sig_handler)
signal.signal(signal.SIGINT,  _sig_handler)

# ---------------------------------------------------------------------------
# Output thread-safe
# ---------------------------------------------------------------------------


def log(*args, **kwargs):
    with _print_lock:
        print(*args, file=sys.stderr, flush=True, **kwargs)

# ---------------------------------------------------------------------------
# Verificação de autenticação
# ---------------------------------------------------------------------------


def check_auth():
    """Verifica gws auth status e aborta com mensagem útil se necessário."""
    try:
        result = subprocess.run(
            ["gws", "auth", "status"],
            capture_output=True, text=True, timeout=15,
        )
        raw = result.stdout + result.stderr
        try:
            data = _parse_gws_output(raw)
        except ValueError:
            return  # não conseguiu parsear — deixa o gws falhar depois

        if not isinstance(data, dict):
            return

        if data.get("token_valid", True):
            return  # tudo certo

        reason = str(data.get("reason", "")).lower()
        if "rapt" in reason or "invalid_rapt" in reason:
            print(
                "\n❌  Token expirado (invalid_rapt).\n"
                "   Execute no terminal e depois retome:\n"
                "   ! gws auth login\n",
                file=sys.stderr,
            )
        else:
            print(
                f"\n❌  Autenticação inválida ({data.get('reason', 'motivo desconhecido')}).\n"
                "   Execute: ! gws auth login\n",
                file=sys.stderr,
            )
        sys.exit(1)

    except FileNotFoundError:
        print(
            "\n❌  gws não encontrado. Instale com:\n"
            "   npm install -g @googleworkspace/cli\n",
            file=sys.stderr,
        )
        sys.exit(1)
    except subprocess.TimeoutExpired:
        pass  # timeout na verificação — continua e deixa o gws falhar depois

# ---------------------------------------------------------------------------
# Helpers gws
# ---------------------------------------------------------------------------


def _parse_gws_output(output: str):
    """Ignora linhas de log antes do JSON e retorna o objeto parseado."""
    lines = output.strip().split("\n")
    json_start = next(
        (i for i, line in enumerate(lines) if line.startswith(("{", "["))), None
    )
    if json_start is None:
        raise ValueError(f"gws não retornou JSON. Saída:\n{output}")
    return json.loads("\n".join(lines[json_start:]))


def gws_to_file(dest_name: str, *args) -> Path:
    """
    Executa gws com -o <dest_name> usando TEMP_DIR como CWD.
    dest_name deve ser um nome simples (sem barra).
    """
    subprocess.run(
        ["gws"] + list(args) + ["-o", dest_name],
        capture_output=True,
        check=True,
        cwd=str(TEMP_DIR),
    )
    return TEMP_DIR / dest_name

# ---------------------------------------------------------------------------
# Capa (com fallback automático para pasta FINALIZADO)
# ---------------------------------------------------------------------------


def resolve_capa_id(config: dict) -> str:
    """
    Retorna o ID da capa. Se capa_id for null/vazio, busca automaticamente
    na pasta indicada por capa_fallback_folder_id (normalmente FINALIZADO).
    """
    capa_id = config.get("capa_id")
    if capa_id:
        return capa_id

    fallback_id = config.get("capa_fallback_folder_id")
    if not fallback_id:
        print(
            "ERRO FATAL: capa_id não fornecido e capa_fallback_folder_id não configurado.",
            file=sys.stderr,
        )
        sys.exit(1)

    log("Capa não encontrada na raiz. Buscando em FINALIZADO…")
    result = subprocess.run(
        ["gws", "drive", "files", "list",
         "--params", json.dumps({
             "q": (
                 f'"{fallback_id}" in parents'
                 ' and name contains "#CAPA"'
                 ' and mimeType="application/pdf"'
             ),
             "supportsAllDrives": True,
             "includeItemsFromAllDrives": True,
             "corpora": "allDrives",
             "fields": "files(id,name)",
         })],
        capture_output=True, text=True, check=True,
    )
    data  = _parse_gws_output(result.stdout)
    files = data.get("files", [])

    if not files:
        print(
            "ERRO FATAL: capa (#CAPA …pdf) não encontrada na raiz nem em FINALIZADO.",
            file=sys.stderr,
        )
        sys.exit(1)

    capa = files[0]
    log(f"  → Capa encontrada em FINALIZADO: {capa['name']}")
    return capa["id"]


def download_capa(capa_id: str) -> Path:
    """Baixa o PDF de capa para TEMP_DIR."""
    return gws_to_file(
        "capa.pdf",
        "drive", "files", "get",
        "--params", json.dumps({
            "fileId": capa_id,
            "supportsAllDrives": True,
            "alt": "media",
        }),
    )

# ---------------------------------------------------------------------------
# Limpeza de nome
# ---------------------------------------------------------------------------


def clean_name(name: str) -> str:
    """Remove a extensão .docx (case-insensitive) que possa estar no meio ou fim do nome."""
    return re.sub(r"\.docx\b", "", name, flags=re.IGNORECASE).strip()

# ---------------------------------------------------------------------------
# Deduplicação de entrada
# ---------------------------------------------------------------------------


def dedup_docs(docs: list) -> list:
    """
    Remove entradas com nome duplicado (após limpeza), emitindo aviso para cada uma.
    Mantém o primeiro arquivo encontrado para cada nome.
    """
    seen: dict[str, str] = {}  # pdf_name → doc_id
    result = []
    for doc in docs:
        pdf_name = clean_name(doc["name"]) + ".pdf"
        if pdf_name in seen:
            log(
                f"⚠️  DUPLICATA ignorada: '{doc['name']}' (ID: {doc['id']}) gera o mesmo "
                f"arquivo que o ID {seen[pdf_name]}. Verifique e remova o duplicado no Drive."
            )
        else:
            seen[pdf_name] = doc["id"]
            result.append(doc)
    return result

# ---------------------------------------------------------------------------
# Conversão / export de documento
# ---------------------------------------------------------------------------


def export_gdoc_as_pdf(file_id: str, dest_name: str) -> Path:
    """Exporta um Google Doc nativo como PDF."""
    return gws_to_file(
        dest_name,
        "drive", "files", "export",
        "--params", json.dumps({"fileId": file_id, "mimeType": "application/pdf"}),
    )


def convert_docx_to_pdf(file_id: str, dest_name: str) -> Path:
    """
    Converte .docx → PDF via Drive API:
      1. Baixa o .docx
      2. Upload convertendo para Google Doc (registra para limpeza)
      3. Exporta o Google Doc como PDF
      4. Apaga o Google Doc temporário
    """
    raw_name = f"raw_{file_id}.docx"

    # 1. Download
    gws_to_file(
        raw_name,
        "drive", "files", "get",
        "--params", json.dumps({
            "fileId": file_id,
            "supportsAllDrives": True,
            "alt": "media",
        }),
    )

    # 2. Upload com conversão
    result = subprocess.run(
        [
            "gws", "drive", "files", "create",
            "--json", json.dumps({
                "name": f"_vde_temp_{file_id}",
                "mimeType": MIME_GDOC,
            }),
            "--params", json.dumps({"supportsAllDrives": True}),
            "--upload", raw_name,
            "--upload-content-type", MIME_DOCX,
        ],
        capture_output=True, text=True, check=True,
        cwd=str(TEMP_DIR),
    )
    temp_doc    = _parse_gws_output(result.stdout)
    temp_doc_id = temp_doc["id"]
    _register_temp_doc(temp_doc_id)   # garante limpeza mesmo em crash

    try:
        # 3. Export PDF
        export_gdoc_as_pdf(temp_doc_id, dest_name)
    finally:
        # 4. Apaga o GDoc temporário
        try:
            subprocess.run(
                ["gws", "drive", "files", "delete",
                 "--params", json.dumps({
                     "fileId": temp_doc_id,
                     "supportsAllDrives": True,
                 })],
                capture_output=True,
            )
        except Exception:
            pass
        _unregister_temp_doc(temp_doc_id)
        (TEMP_DIR / raw_name).unlink(missing_ok=True)

    return TEMP_DIR / dest_name

# ---------------------------------------------------------------------------
# Merge e upload
# ---------------------------------------------------------------------------


def merge_pdfs(cover_path: Path, doc_path: Path, output_path: Path) -> int:
    """Combina capa + documento. Retorna número total de páginas."""
    try:
        from pypdf import PdfReader, PdfWriter
    except ImportError:
        print("ERRO: pypdf não instalado. Execute: pip3 install pypdf", file=sys.stderr)
        sys.exit(1)

    writer = PdfWriter()
    for page in PdfReader(str(cover_path)).pages:
        writer.add_page(page)
    for page in PdfReader(str(doc_path)).pages:
        writer.add_page(page)
    with open(output_path, "wb") as f:
        writer.write(f)
    return len(writer.pages)


def upload_pdf(file_path: Path, name: str, parent_folder_id: str):
    """Faz upload do PDF para a pasta VERSÃO FINAL."""
    subprocess.run(
        [
            "gws", "drive", "files", "create",
            "--json", json.dumps({"name": name, "parents": [parent_folder_id]}),
            "--params", json.dumps({"supportsAllDrives": True}),
            "--upload", file_path.name,          # relativo ao cwd=TEMP_DIR
            "--upload-content-type", "application/pdf",
        ],
        capture_output=True, check=True,
        cwd=str(TEMP_DIR),
    )

# ---------------------------------------------------------------------------
# Processamento de um documento (executado em thread)
# ---------------------------------------------------------------------------


def _process_one(doc: dict, capa_path: Path, versao_final_id: str,
                 existing_files: set, idx: int, total: int) -> dict:
    """Processa um único documento e retorna o resultado."""
    name     = clean_name(doc["name"])
    pdf_name = name + ".pdf"
    mime     = doc.get("mimeType", MIME_GDOC)
    short    = mime.split(".")[-1]   # "document" ou "wordprocessingml.document"
    label    = "gdoc" if mime == MIME_GDOC else "docx"

    log(f"[{idx}/{total}] {name}  ({label})")

    if pdf_name in existing_files:
        log(f"  [{idx}/{total}] ○ pulado — já existe na VERSÃO FINAL")
        return {"name": pdf_name, "status": "skipped", "reason": "já existe"}

    dest_name  = f"doc_{doc['id']}.pdf"
    final_name = f"final_{doc['id']}.pdf"
    final_path = TEMP_DIR / final_name

    try:
        if mime == MIME_DOCX:
            log(f"  [{idx}/{total}] → convertendo .docx via Drive…")
            doc_path = convert_docx_to_pdf(doc["id"], dest_name)
        else:
            log(f"  [{idx}/{total}] → exportando Google Doc…")
            doc_path = export_gdoc_as_pdf(doc["id"], dest_name)

        pages = merge_pdfs(capa_path, doc_path, final_path)
        upload_pdf(final_path, pdf_name, versao_final_id)

        log(f"  [{idx}/{total}] ✓ {name} — {pages} págs")
        return {"name": pdf_name, "status": "ok", "pages": pages}

    except subprocess.CalledProcessError as e:
        raw = e.stderr or b""
        msg = (raw.decode("utf-8", errors="replace") if isinstance(raw, bytes) else raw).strip() or "sem detalhes"
        log(f"  [{idx}/{total}] ✗ {name} — ERRO: {msg}")
        return {"name": pdf_name, "status": "error", "reason": msg}

    except Exception as e:
        log(f"  [{idx}/{total}] ✗ {name} — ERRO: {e}")
        return {"name": pdf_name, "status": "error", "reason": str(e)}

    finally:
        (TEMP_DIR / dest_name).unlink(missing_ok=True)
        final_path.unlink(missing_ok=True)

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main():
    # 1. Verifica autenticação antes de qualquer operação
    check_auth()

    if not CONFIG_PATH.exists():
        print(f"ERRO: {CONFIG_PATH} não encontrado.", file=sys.stderr)
        sys.exit(1)

    config          = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    versao_final_id = config["versao_final_id"]
    existing_files  = set(config.get("existing_files", []))
    docs            = config.get("docs", [])

    if not docs:
        print(json.dumps([], ensure_ascii=False))
        return

    # 2. Deduplicação de entrada (avisos + remoção de duplicatas)
    docs = dedup_docs(docs)
    total = len(docs)

    # 3. Resolve e baixa a capa (com fallback automático para FINALIZADO)
    log("Resolvendo capa…")
    capa_id = resolve_capa_id(config)
    try:
        capa_path = download_capa(capa_id)
        log(f"  → Capa baixada (ID: {capa_id})")
    except subprocess.CalledProcessError as e:
        print(f"ERRO FATAL: não foi possível baixar a capa (ID: {capa_id}).", file=sys.stderr)
        print(e.stderr, file=sys.stderr)
        sys.exit(1)

    # 4. Processar docs em paralelo — exibe progresso em tempo real
    log(f"\nProcessando {total} documento(s) com até {MAX_WORKERS} em paralelo…\n")

    results: list[dict | None] = [None] * total

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {
            executor.submit(
                _process_one, doc, capa_path, versao_final_id,
                existing_files, i + 1, total
            ): i
            for i, doc in enumerate(docs)
        }
        done = 0
        for future in as_completed(futures):
            idx = futures[future]
            results[idx] = future.result()
            done += 1

            # Resumo parcial em tempo real
            ok      = sum(1 for r in results if r and r["status"] == "ok")
            skipped = sum(1 for r in results if r and r["status"] == "skipped")
            errors  = sum(1 for r in results if r and r["status"] == "error")
            log(f"  ── progresso: {done}/{total} concluídos  "
                f"[✓ {ok} enviados · ○ {skipped} pulados · ✗ {errors} erros]")

    # 5. Resumo final
    ok      = sum(1 for r in results if r and r["status"] == "ok")
    skipped = sum(1 for r in results if r and r["status"] == "skipped")
    errors  = sum(1 for r in results if r and r["status"] == "error")

    log(f"\n{'='*50}")
    log(f"  Total: {total} docs  |  ✓ {ok} enviados  |  ○ {skipped} pulados  |  ✗ {errors} erros")

    if errors:
        log("\n  Documentos com erro:")
        for r in results:
            if r and r["status"] == "error":
                log(f"    ✗ {r['name']}: {r['reason']}")

    log(f"{'='*50}\n")

    # 6. Limpeza final
    capa_path.unlink(missing_ok=True)
    try:
        TEMP_DIR.rmdir()
    except Exception:
        pass

    # Saída JSON para o stdout (consumida pelo Claude)
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
