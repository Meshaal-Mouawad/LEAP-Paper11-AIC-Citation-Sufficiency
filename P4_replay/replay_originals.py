"""P4 original-source replay; use from the R5_P3 package. Offline.
Run only during P4: python project/P4_replay/replay_originals.py --out project/P4_replay/results
This checks the newly recovered DOCX and released graph against frozen historical outputs.
It does not rerun earlier validated analyses or equate a Git tag with its release asset.
"""
import argparse, csv, hashlib, io, json, platform, subprocess, sys, tempfile
from pathlib import Path
from zipfile import ZipFile
from rdflib import Graph, Namespace, RDF
from importlib.metadata import version

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def csvrows(path):
    with path.open(newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True, type=Path)
    args=p.parse_args()
    dest=args.out.resolve()
    if dest.exists(): raise FileExistsError("Choose a new output directory; do not overwrite evidence.")
    dest.mkdir(parents=True)
    inp=HERE/"inputs"
    doc=inp/"walters_s2.docx"
    ttl=inp/"provenance-v0.18.0.ttl"
    checksum=inp/"checksums-v0.18.0.sha256"
    wb=inp/"walters_s3.xlsx"
    checks=[]
    def ck(label, actual, expected):
        checks.append({"check":label,"match":actual==expected,"actual":actual,"expected":expected})
    ck("DOCX SHA256",sha(doc),"ff3252bfc86242c6a687d9710d107512fca4b72bc58968c482685f81adeb51bb")
    ck("Workbook SHA256",sha(wb),"c35535822a581e2692b572c6e3fd09f63b67fc6947a5d75d234ec5dbe7530cef")
    ck("Graph SHA256",sha(ttl),"3052533609f6c73b4c0e686e45aa88abc388eeba827d02eb518cd47163535657")
    ck("Checksum manifest SHA256",sha(checksum),"627cd11960336f1ab4ae82626d213eeafec29b0bb60fee6c595abdc80a1ccfec")
    published=dict((line.split()[1],line.split()[0]) for line in checksum.read_text().splitlines() if line.strip())
    ck("Publisher graph manifest",sha(ttl),published["provenance-v0.18.0.ttl"])
    if not all(x["match"] for x in checks):
        (dest/"receipt.json").write_text(json.dumps({"checks":checks,"status":"INPUT MISMATCH"},indent=2))
        return 1
    with tempfile.TemporaryDirectory() as td:
        t=Path(td)
        import shutil
        shutil.copytree(ROOT/"OriginalSI",t,dirs_exist_ok=True)
        for script,sub,summary,rows in [
            ("match_transcripts.py","literal","transcript_results.json","transcript_matches.csv"),
            ("rank_transcripts.py","ranked","ranked_results.json","ranked_matches.csv")]:
            target=dest/sub
            cp=subprocess.run([sys.executable,str(t/"corpus"/script),"--workbook",str(wb),
                "--documents",str(doc),"--out",str(target)],capture_output=True,text=True)
            (dest/(sub+".log")).write_text(cp.stdout+"\n"+cp.stderr)
            ck(sub+" exit status",cp.returncode,0)
            if cp.returncode==0:
                ck(sub+" summary",json.loads((target/summary).read_text()),json.loads((t/"corpus"/summary).read_text()))
                actual,expected=csvrows(target/rows),csvrows(t/"corpus"/rows)
                ck(sub+" row count",len(actual),len(expected))
                mismatch=[i for i,(a,b) in enumerate(zip(actual,expected),start=1) if a!=b]
                ck(sub+" row mismatch positions",mismatch,[])
        archived=json.loads((t/"external/observed/result.json").read_text())
        g=Graph().parse(str(ttl),format="turtle")
        ap=Namespace("https://w3id.org/aiprov/ns#"); prov=Namespace("http://www.w3.org/ns/prov#")
        counts={"triples":len(g),"sources":len(set(g.subjects(RDF.type,ap.Source))),"claims":len(set(g.subjects(RDF.type,ap.Claim)))}
        expect={r["quantity"]:r["v0.18.0_graph"] for r in archived["quantities"]}
        ck("Released graph counts",counts,expect)
        claims=[{"claim":str(s),"generating_activity":sorted(str(x) for x in g.objects(s,prov.wasGeneratedBy)),
          "attributed_agent":sorted(str(x) for x in g.objects(s,prov.wasAttributedTo)),
          "verification_state":sorted(str(x) for x in g.objects(s,ap.verificationState))}
          for s in sorted(set(g.subjects(RDF.type,ap.Claim)))]
        ck("Released graph explicit claim records",claims,archived["claim_records"])
        # Second query procedure for counts on the same exact artifact.
        qcounts={}
        for k,query in {
          "triples":"SELECT (COUNT(*) AS ?n) WHERE { ?s ?p ?o }",
          "sources":"SELECT (COUNT(DISTINCT ?s) AS ?n) WHERE { ?s a <https://w3id.org/aiprov/ns#Source> }",
          "claims":"SELECT (COUNT(DISTINCT ?s) AS ?n) WHERE { ?s a <https://w3id.org/aiprov/ns#Claim> }"}.items():
            qcounts[k]=int(next(iter(g.query(query)))[0])
        ck("SPARQL count cross-check",qcounts,counts)
        (dest/"released_graph.json").write_text(json.dumps({"counts":counts,"claim_records":claims,"sparql_counts":qcounts},indent=2)+"\n")
    result={"stage":"P4","python":platform.python_version(),"rdflib":version("rdflib"),
      "checks":checks,"status":"PASS" if all(x["match"] for x in checks) else "DIFFERENCE",
      "boundary":"Exact released graph only; earlier historical and Git-tree graph receipts are retained separately. Transcript replay targets archived parent-document retrieval, not bibliographic truth."}
    (dest/"receipt.json").write_text(json.dumps(result,indent=2)+"\n")
    print(result["status"],sum(x["match"] for x in checks),"/",len(checks))
    return int(result["status"]!="PASS")
if __name__=="__main__": sys.exit(main())
