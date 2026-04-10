#!/usr/bin/env python3
"""
process_batch.py — VDE Concursos PDF Assembly
Lê /tmp/batch_config.json, aplica capa nos Google Docs e faz upload para o Drive.

Configuração esperada em batch_config.json:
{
  "capa_id":        "ID do arquivo PDF de capa no Drive",
  "versao_final_id":"ID da pasta VERSÃO FINAL no Drive",
  "existing_files": ["lista", "de", "nomes.pdf", "já existentes"],
  "docs": [
    {"id": "DOC_ID", "name": "Nome do documento sem extensão"}
  ]
}
"""

import subprocess
import json
import os
import sys
import tempfile
from pathlib import Path

CONFIG_PATH = Path("/tmp/batch_config.json")
TEMP_DIR = Path(tempfile.mkdtemp(prefix="vde_pdf_"))


def gws(*args):
    """Executa gws e retorna o JSON da saída, ignorando linhas de log."""
    result = subprocess.run(
        ["gws"] + list(args),
        capture_output=True,
        text=True,
        check=True,
    )
    output = result.stdout.strip()
    if not output:
        return {}
    lines = output.split("\n")
    # Ignora linhas de log antes do início do JSON
    json_start = next(
        (i for i, line in enumerate(lines) if line.startswith(("{", "["))),
        None,
    )
    if json_start is None:
        raise ValueError(f"gws não retornou JSON. Saída:\n{output}")
    return json.loads("\n".join(lines[json_start:]))


def download_file(file_id: str, dest: Path, *, export_mime: str = None):
    """Baixa um arquivo do Drive. Se export_mime for passado, usa export (Google Docs)."""
    if export_mime:
        cmd = [
            "gws", "drive", "files", "export",
            "--params", json.dumps({"fileId": file_id, "mimeType": export_mime}),
            "-o", str(dest),
        ]
    else:
        cmd = [
            "gws", "drive", "files", "get",
            "--params", json.dumps({"fileId": file_id, "supportsAllDrives": True, "alt": "media"}),
            "-o", str(dest),
        ]
    subprocess.run(cmd, capture_output=True, check=True)


def merge_pdfs(cover_path: Path, doc_path: Path, output_path: Path):
    """Combina capa + documento em output_path."""
    try:
        from pypdf import PdfReader, PdfWriter
    except ImportError:
        print("ERRO: pypdf não está instalado. Execute: pip3 install pypdf", file=sys.stderr)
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
    """Faz upload do PDF para a pasta destino no Drive."""
    subprocess.run(
        [
            "gws", "drive", "files", "create",
            "--json", json.dumps({"name": name, "parents": [parent_folder_id]}),
            "--params", json.dumps({"supportsAllDrives": True}),
            "--upload", str(file_path),
            "--upload-content-type", "application/pdf",
        ],
        capture_output=True,
        check=True,
    )


def cleanup(*paths: Path):
    """Remove arquivos temporários silenciosamente."""
    for p in paths:
        try:
            p.unlink(missing_ok=True)
        except Exception:
            pass


def main():
    if not CONFIG_PATH.exists():
        print(f"ERRO: {CONFIG_PATH} não encontrado.", file=sys.stderr)
        sys.exit(1)

    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    capa_id         = config["capa_id"]
    versao_final_id = config["versao_final_id"]
    existing_files  = set(config.get("existing_files", []))
    docs            = config["docs"]

    if not docs:
        print(json.dumps([], ensure_ascii=False))
        return

    # Baixa a capa uma única vez
    capa_path = TEMP_DIR / "capa.pdf"
    try:
        download_file(capa_id, capa_path)
    except subprocess.CalledProcessError as e:
        print(f"ERRO FATAL: não foi possível baixar a capa (ID: {capa_id}).", file=sys.stderr)
        print(e.stderr, file=sys.stderr)
        sys.exit(1)

    results = []
    total = len(docs)

    for i, doc in enumerate(docs, 1):
        pdf_name = doc["name"] + ".pdf"
        print(f"[{i}/{total}] {doc['name']}...", file=sys.stderr)

        # Pula duplicatas
        if pdf_name in existing_files:
            results.append({"name": pdf_name, "status": "skipped", "reason": "já existe"})
            print(f"  → pulado (já existe)", file=sys.stderr)
            continue

        doc_path   = TEMP_DIR / f"doc_{doc['id']}.pdf"
        final_path = TEMP_DIR / f"final_{doc['id']}.pdf"

        try:
            # Exporta Google Doc como PDF
            download_file(doc["id"], doc_path, export_mime="application/pdf")

            # Merge: capa + documento
            total_pages = merge_pdfs(capa_path, doc_path, final_path)

            # Upload para VERSÃO FINAL
            upload_pdf(final_path, pdf_name, versao_final_id)

            results.append({"name": pdf_name, "status": "ok", "pages": total_pages})
            print(f"  → ok ({total_pages} páginas)", file=sys.stderr)

        except subprocess.CalledProcessError as e:
            stderr_msg = e.stderr.strip() if e.stderr else "sem detalhes"
            results.append({"name": pdf_name, "status": "error", "reason": stderr_msg})
            print(f"  → ERRO: {stderr_msg}", file=sys.stderr)

        except Exception as e:
            results.append({"name": pdf_name, "status": "error", "reason": str(e)})
            print(f"  → ERRO: {e}", file=sys.stderr)

        finally:
            cleanup(doc_path, final_path)

    # Limpeza final
    cleanup(capa_path)
    try:
        TEMP_DIR.rmdir()
    except Exception:
        pass

    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
