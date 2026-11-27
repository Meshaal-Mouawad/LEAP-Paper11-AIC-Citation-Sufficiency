"""Bind one declared tool-generated sentence to a unique occurrence in a manuscript.

create writes the supplement record. verify re-extracts the text and checks the
full-file digest, title, exact selector, and generation payload in the deposit.
"""
import argparse
import base64
import json
from pathlib import Path
import subprocess
from uuid import UUID, uuid5
from zipfile import ZipFile
from xml.etree import ElementTree as ET

from register import Register, digest, read_graph


SENTENCE = "A correction follows the recorded material dependencies to the manuscript passages that used them."
GENERATION = "urn:uuid:c1996829-d9dc-4b8c-94df-33fd79e93844"
VERSION = "urn:uuid:6ded50a8-f2d0-4d8e-992d-18eb4b949fc5"
# A work or use changes identity if the underlying manuscript changes.
LOCAL = UUID("fa1b1362-df05-4bd1-97e8-5e54cf54e3ca")
DEFAULT = "Local manuscript supplied for submission"


def document_text(path):
    if path.suffix.lower() == ".docx":
        word = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        with ZipFile(path) as archive:
            root = ET.fromstring(archive.read("word/document.xml"))
        paragraphs = ["".join(t.text or "" for t in paragraph.iter(word + "t"))
                      for paragraph in root.iter(word + "p")]
        return "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "\n".join(paragraphs)
    if path.suffix.lower() == ".pdf":
        result = subprocess.run(["pdftotext", "-enc", "UTF-8", "-nopgbrk", str(path), "-"],
                                check=True, capture_output=True)
        return "application/pdf", result.stdout.decode("utf-8")
    if path.suffix.lower() in {".tex", ".md", ".txt"}:
        return {".tex":"application/x-tex", ".md":"text/markdown", ".txt":"text/plain"}[path.suffix.lower()], path.read_text(encoding="utf-8")
    raise ValueError("Supported manuscript forms: .docx, .pdf, .tex, .md, .txt")


def record(path, label=DEFAULT):
    media_type, body = document_text(path)
    canonical = " ".join(body.split())
    count = canonical.count(SENTENCE)
    if count != 1:
        raise ValueError(f"Expected one literal occurrence after whitespace normalization, found {count}")
    file_digest = digest(path.read_bytes())
    # Local policy uses one identifier per manuscript serialization/digest. The AIC
    # generation and version identifiers above remain independent of byte identity.
    work_id = "urn:uuid:" + str(uuid5(LOCAL, "work/" + file_digest))
    use_id = "urn:uuid:" + str(uuid5(LOCAL, "use/" + work_id + "/" + VERSION))
    return {"profile":"LEAP-AIC/0.2",
            "generations":[{"id":GENERATION,"access":"open","agent":"A1 identifier specialist, LEAP-AIC authoring session",
                            "provider":"OpenAI","model":None,"snapshot":None,"basis":"reported"}],
            "versions":[{"id":VERSION,"access":"open","generation":GENERATION,"creator":"A1 identifier specialist",
                         "media_type":"text/plain; charset=UTF-8","digest":digest(SENTENCE.encode("utf-8")),
                         "bytes_b64":base64.b64encode(SENTENCE.encode("utf-8")).decode("ascii"),"dependencies":[]}],
            "sources":[],"works":[{"id":work_id,"access":"open","label":label,"media_type":media_type,"digest":file_digest}],
            "uses":[{"id":use_id,"access":"open","work":work_id,"version":VERSION,
                     "selector":{"type":"TextQuoteSelector","exact":SENTENCE},"relation":"quotes"}],
            "supports":[],"reviews":[]}


def verify(manuscript, stored):
    actual = record(manuscript, stored["works"][0]["label"])
    Register(stored)
    if actual != stored:
        raise ValueError("Record differs from the binding reconstructed from this manuscript")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["create","verify"])
    parser.add_argument("manuscript", type=Path)
    parser.add_argument("deposit", type=Path)
    parser.add_argument("--title", default=DEFAULT)
    args = parser.parse_args()
    if args.action == "create":
        graph = record(args.manuscript, args.title)
        Register(graph)
        args.deposit.write_text(json.dumps(graph,indent=2,ensure_ascii=False)+"\n", encoding="utf-8")
    else:
        graph = read_graph(args.deposit)
        verify(args.manuscript,graph)
    print("Verified unique manuscript selector and complete-file digest")
    print(graph["uses"][0]["id"])


if __name__ == "__main__":
    main()
