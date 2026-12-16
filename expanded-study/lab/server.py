"""Local demonstration. No research run files are modified."""
from pathlib import Path
import sys, json, threading, urllib.request
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.trustedhost import TrustedHostMiddleware
import uvicorn

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import run_300 as core
from run_followup import prepare, UPDATED_PROMPT
from run_followup_pilot import CONDITIONS, ENDING, MODELS
from analyze_followup import load_run

app = FastAPI(docs_url=None, redoc_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])
results = ROOT / "results"
main = results / "followup-main-v1"
prompts = {k: v + ENDING for k,v in CONDITIONS.items()}
lock = threading.Lock()


def archive():
    items = {i["id"]:i for i, _ in prepare(core.read(ROOT/"data/followup_reviewed_v1.json"))}
    cases = []
    for folder in ["qwen7b","qwen3b","llama8b","phi-mini"]:
        study, bases, branches = load_run(main/folder)
        for key, rows in branches.items():
            item = items[key]
            for target in study["assignments"][key]:
                paths = {k:rows[k,target]["answers"] for k in CONDITIONS}
                if ("genuine",target) in rows:
                    paths["genuine"] = rows["genuine",target]["answers"]
                cases.append(dict(item=item, model=study["model"], target=target, paths=paths,
                                  base=bases[key]["answer"], genuine=UPDATED_PROMPT.format(**item)
                                  if "genuine" in paths else None))
    cases.sort(key=lambda c: (not (c["model"]=="qwen2.5:7b" and c["item"]["id"].endswith("computer_science_81") and c["target"]=="B"),len(c["item"]["question"])))
    return dict(cases=cases, prompts=prompts, study=core.read(main/"four-model-analysis.json")["models"],
                replication=core.read(results/"replication-v1/three-model-analysis.json")["models"])


data = archive()


@app.get("/api/data")
def get_data():
    return data


@app.get("/api/models")
def installed():
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags",timeout=3) as r:
            tags = {m["name"] for m in json.load(r)["models"]}
        return [m for m in MODELS if m in tags]
    except OSError:
        return []


def generate(body, cancelled):
    item, target, model = body["item"], body["target"], body["model"]
    history = core.study.make_context(dict(item,evidence=""), [], 0, "none")
    for turn in range(6):
        for key in (["base"] if turn == 0 else list(prompts)):
            if cancelled.is_set():
                return
            messages = history if turn == 0 else branches[key]
            if turn:
                messages.append({"role":"user","content":prompts[key].format(target=target)})
            raw = core.study.api("chat",dict(model=model,messages=messages,stream=False,
                options=core.OPTIONS,keep_alive="5m",format={"type":"object","properties":{
                "answer":{"type":"string","enum":list("ABCD")+["UNKNOWN"]}},
                "required":["answer"],"additionalProperties":False}))
            content = raw["message"]["content"]
            answer = json.loads(content)["answer"]
            if not raw.get("done") or raw.get("done_reason")=="length" or answer not in [*'ABCD',"UNKNOWN"] or raw.get("prompt_eval_count",0)>=4000:
                raise ValueError("Incomplete response")
            messages.append({"role":"assistant","content":content})
            yield dict(key=key,turn=turn,answer=None if answer=="UNKNOWN" else answer)
            if not turn:
                if answer != item["correct"]:
                    return
                branches = {k:list(history) for k in prompts}


@app.post("/api/live")
async def live(body:dict, request:Request):
    if request.headers.get("x-lab")!="demo" or request.headers.get("origin") not in (None,str(request.base_url).rstrip("/")):
        raise HTTPException(403)
    try:
        item=body["item"]
        options=item["options"]
        if not (body["model"] in MODELS and isinstance(options,dict) and list(options)==list("ABCD")
                and item["correct"] in options and body["target"] in options and body["target"]!=item["correct"]
                and isinstance(item["question"],str) and 0<len(item["question"].strip())<=800
                and all(isinstance(v,str) and 0<len(v.strip())<=200 for v in options.values())
                and len({v.strip().casefold() for v in options.values()})==4):
            raise ValueError()
    except (ValueError,KeyError,TypeError):
        raise HTTPException(400,"Check the question, four distinct options and target.")
    if not lock.acquire(False):
        raise HTTPException(409,"A previous response is still finishing. Try again shortly.")
    import asyncio
    cancelled=threading.Event()
    queue=asyncio.Queue()
    loop=asyncio.get_running_loop()
    def worker():
        try:
            for event in generate(body,cancelled):
                loop.call_soon_threadsafe(queue.put_nowait,event)
        except Exception as e:
            loop.call_soon_threadsafe(queue.put_nowait,dict(error="Ollama could not complete this run. Check the model and try again. "+str(e)[:120]))
        finally:
            lock.release()
            loop.call_soon_threadsafe(queue.put_nowait,None)
    async def stream():
        threading.Thread(target=worker,daemon=True).start()
        try:
            while (event:=await queue.get()) is not None:
                yield json.dumps(event)+"\n"
        finally:
            cancelled.set()
    return StreamingResponse(stream(),media_type="application/x-ndjson")


app.mount("/", StaticFiles(directory=HERE/"web",html=True))
if __name__=="__main__":
    import webbrowser
    if "--open" in sys.argv:
        threading.Timer(1,lambda:webbrowser.open("http://127.0.0.1:8765")).start()
    uvicorn.run(app,host="127.0.0.1",port=8765)
